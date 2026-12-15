"""Integration tests for Gemini API, Vertex AI, Agent Engine, offline modes, and shared state."""
import json
from types import SimpleNamespace

from fastapi.testclient import TestClient
from google.adk.events import Event, EventActions
from google.adk.sessions import InMemorySessionService
import pytest

from backend.core.config import Settings
from backend.main import create_app
from backend.services.agent_engine import AgentEngineClient
from backend.services.local_adk import LocalAdkClient
from paint_agent.agents.local_runtime import build_gemini_api_root_agent
from paint_agent.retrieval import LocalCatalogAdapter, load_local_catalog


def _settings(**overrides):
    defaults = {
        "mode": "gemini_api",
        "google_api_key": "",
        "model": "gemini-2.5-flash",
        "local_catalog_path": "",
        "google_cloud_project": "",
        "search_engine_id": "",
        "agent_resource_name": "",
    }
    defaults.update(overrides)
    return Settings(**defaults)


def test_local_catalog_supports_real_and_synthetic_and_colors(tmp_path):
    adapter = LocalCatalogAdapter()
    assert adapter.metadata()["synthetic"] is True
    assert len(adapter.list_all().records) == 2
    assert adapter.search("Show paints in blue").records[0].product_id == "synthetic-sample-gloss"
    assert adapter.search("warm grey").records[0].product_id == "synthetic-sample-matte"
    assert adapter.search("all").status == "ok"
    assert adapter.search("unlisted premium paint").status == "empty"

    custom = tmp_path / "catalog.json"
    custom.write_text(json.dumps({
        "catalog_type": "local_catalog",
        "catalog_version": "2.0.0",
        "products": [{
            "product_id": "real-1",
            "name": "Cymbal Satin",
            "coverage_rate": 12,
            "container_litres": 2.5,
            "price": 30,
            "currency": "USD",
            "source_id": "catalog:real-1",
            "colors": ["sage"],
        }],
    }), encoding="utf-8")
    records, meta = load_local_catalog(custom)
    assert meta["synthetic"] is False and records[0].synthetic is False

    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"catalog_type": "unknown", "catalog_version": "1", "products": []}))
    with pytest.raises(ValueError, match="catalog_type"):
        load_local_catalog(bad)


def test_gemini_api_mode_without_key_has_no_501_and_no_hardcoded_chat():
    app = create_app(app_settings=_settings(mode="gemini_api", google_api_key=""))
    with TestClient(app) as client:
        health = client.get("/api/health").json()
        assert health["mode"] == "gemini_api"
        assert health["agent_ready"] is False
        assert health["key_configured"] is False
        assert "GOOGLE_API_KEY" in health["reason"]

        session = client.post("/api/sessions").json()
        sid = session["session_id"]
        assert session["agent_ready"] is False

        # Chat fails honestly with 503 instead of returning hardcoded demo text.
        chat = client.post(f"/api/sessions/{sid}/chat", json={"message": "Find paint"})
        assert chat.status_code == 503
        assert "GOOGLE_API_KEY" in chat.json()["detail"]

        # All structured UI features still work (no 501).
        products = client.get("/api/products?q=").json()
        assert products["status"] == "ok" and len(products["products"]) == 2
        selected = client.post(f"/api/sessions/{sid}/products/select", json={"product_id": "synthetic-sample-matte"})
        assert selected.status_code == 200
        room = client.post(f"/api/sessions/{sid}/rooms", json={
            "name": "Living", "length": 4, "width": 3, "height": 2.5,
            "windows": 2, "doors": 1, "coats": 2,
        })
        assert room.status_code == 200 and room.json()["estimate"]["total_cost"] == 60

        preview = client.post(f"/api/sessions/{sid}/rooms/what-if", json={"room_name": "Living", "coats": 1})
        assert preview.status_code == 200 and preview.json()["litres"] == 3
        assert client.get(f"/api/sessions/{sid}/state").json()["rooms"][0]["coats"] == 2

        comp = client.post(f"/api/sessions/{sid}/compare", json={
            "product_ids": ["synthetic-sample-matte", "synthetic-sample-gloss"],
        })
        assert comp.status_code == 200 and comp.json()["basis"] == "session_rooms"
        assert comp.json()["products"][0]["product_id"] == "synthetic-sample-matte"

        budget_ok = client.post(f"/api/sessions/{sid}/budget", json={"budget": 70})
        assert budget_ok.status_code == 200 and budget_ok.json()["feasible"] is True
        budget_no = client.post(f"/api/sessions/{sid}/budget", json={"budget": 10})
        assert budget_no.status_code == 200 and budget_no.json()["feasible"] is False

        pdf = client.get(f"/api/sessions/{sid}/report.pdf")
        assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")

        deleted = client.delete(f"/api/sessions/{sid}/rooms/Living")
        assert deleted.status_code == 200 and deleted.json()["rooms"] == []
        assert client.get(f"/api/sessions/{sid}/estimate").status_code == 422


def test_gemini_api_agent_factory_preserves_vertex_root_agent():
    from paint_agent.agent import root_agent as vertex_root

    catalog = LocalCatalogAdapter()
    local_root = build_gemini_api_root_agent(
        api_key="dummy-key-never-called",
        model="gemini-2.5-flash",
        catalog=catalog,
    )
    assert local_root.name == "product_selector"
    assert local_root.model.model == "gemini-2.5-flash"
    assert local_root.model.api_client.vertexai is False
    assert local_root.sub_agents[0].name == "room_planner_agent"
    assert local_root.sub_agents[0].sub_agents[0].name == "coverage_calculator_agent"
    assert local_root.sub_agents[0].model.api_client.vertexai is False
    # Original Vertex agent remains untouched.
    assert isinstance(vertex_root.model, str)


def test_bidirectional_adk_state_sync_and_secret_redaction():
    secret_key = "test-secret-key-xyz-12345"
    svc = InMemorySessionService()
    captured = {}

    class FakeRunner:
        async def run_async(self, *, user_id, session_id, new_message, state_delta=None):
            adk_session = await svc.get_session(
                app_name="cymbal_paint_gemini_api",
                user_id=user_id,
                session_id=session_id,
            )
            captured["before_delta"] = dict(adk_session.state)
            captured["state_delta"] = dict(state_delta or {})
            # Simulate a tool call returning catalog results and updating ROOMS.
            ev_state = Event(
                invocation_id="inv-1",
                author="room_planner_agent",
                actions=EventActions(state_delta={
                    "ROOMS": {
                        **(state_delta or {}).get("ROOMS", adk_session.state.get("ROOMS", {})),
                        "Bedroom": {"name": "Bedroom", "area": 20.0, "coats": 1},
                    },
                }),
            )
            await svc.append_event(session=adk_session, event=ev_state)

            catalog_payload = LocalCatalogAdapter().search("Matte").records[0].to_dict()
            yield SimpleNamespace(
                author="search_agent",
                content=None,
                is_final_response=lambda: False,
                get_function_calls=lambda: [SimpleNamespace(name="search_catalog")],
                get_function_responses=lambda: [
                    SimpleNamespace(
                        name="search_catalog",
                        response={"status": "ok", "products": [catalog_payload]},
                    )
                ],
            )
            yield SimpleNamespace(
                author="product_selector",
                content=SimpleNamespace(parts=[SimpleNamespace(text="Added Bedroom and found Matte.")]),
                is_final_response=lambda: True,
                get_function_calls=lambda: (),
                get_function_responses=lambda: (),
            )

    adk_client = LocalAdkClient(
        runtime_kind="gemini_api",
        api_key=secret_key,
        model="gemini-2.5-flash",
        runner=FakeRunner(),
        session_service=svc,
    )
    app = create_app(
        app_settings=_settings(mode="gemini_api", google_api_key=secret_key),
        local_adk_client=adk_client,
    )
    with TestClient(app) as client:
        health = client.get("/api/health").json()
        assert secret_key not in json.dumps(health)
        sid = client.post("/api/sessions").json()["session_id"]

        client.post(f"/api/sessions/{sid}/products/select", json={"product_id": "synthetic-sample-matte"})
        client.post(f"/api/sessions/{sid}/rooms", json={
            "name": "Living", "length": 4, "width": 3, "height": 2.5,
            "windows": 2, "doors": 1, "coats": 2,
        })
        chat = client.post(f"/api/sessions/{sid}/chat", json={"message": "Add Bedroom"})
        assert chat.status_code == 200
        body = chat.json()
        assert body["text"] == "Added Bedroom and found Matte."
        assert captured["before_delta"]["SELECTED_PAINT"] == "Sample Matte (Synthetic)"
        assert "Living" in captured["before_delta"]["ROOMS"]
        assert len(body["data"]["products"]) == 1
        assert {r["name"] for r in body["data"]["rooms"]} == {"Living", "Bedroom"}
        assert body["data"]["estimate"]["litres"] == 8.0
        assert any(ev["label"] == "search_catalog" for ev in body["events"])

        # UI room deletion propagates back to ADK session state.
        client.delete(f"/api/sessions/{sid}/rooms/Living")
        session_obj = next(iter(app.state.sessions._sessions.values()))
        import asyncio
        adk_after = asyncio.run(svc.get_session(
            app_name="cymbal_paint_gemini_api",
            user_id=session_obj.user_id,
            session_id=session_obj.adk_session_id,
        ))
        assert set(adk_after.state["ROOMS"].keys()) == {"Bedroom"}

        # Secret keys in upstream exceptions are redacted from HTTP responses.
        async def leaky_error(**_kwargs):
            raise RuntimeError(f"upstream rejected {secret_key}")
            yield  # pragma: no cover

        adk_client.runner.run_async = leaky_error
        err_resp = client.post(f"/api/sessions/{sid}/chat", json={"message": "retry"})
        assert err_resp.status_code == 503
        assert secret_key not in err_resp.json()["detail"]
        assert "[REDACTED]" in err_resp.json()["detail"]


def test_local_adk_and_agent_engine_modes_have_no_501_and_fail_honestly():
    for mode in ("local_adk", "agent_engine"):
        app = create_app(app_settings=_settings(mode=mode))
        with TestClient(app) as client:
            assert client.get("/api/health").json()["agent_ready"] is False
            sid = client.post("/api/sessions").json()["session_id"]
            assert client.post(f"/api/sessions/{sid}/chat", json={"message": "hi"}).status_code == 503
            products = client.get("/api/products").json()
            assert products["status"] == "ok"
            assert "Vertex AI" in products["catalog"]["source_label"]

    class FakeEngine:
        async def async_create_session(self, *, user_id):
            return {"id": "remote-1"}

        async def async_stream_query(self, *, user_id, session_id, message):
            yield {"author": "product_selector", "content": {"parts": [{"text": "Cloud reply."}]}}

    engine_client = AgentEngineClient(project="demo", agent_resource_name="res", agent=FakeEngine())
    app = create_app(
        app_settings=_settings(mode="agent_engine", google_cloud_project="demo", agent_resource_name="res"),
        agent_engine_client=engine_client,
    )
    with TestClient(app) as client:
        sid = client.post("/api/sessions").json()["session_id"]
        reply = client.post(f"/api/sessions/{sid}/chat", json={"message": "hello"})
        assert reply.status_code == 200
        assert reply.json()["text"] == "Cloud reply."
        assert reply.json()["events"][0]["label"] == "product_selector"


def test_cors_allows_both_localhost_and_loopback():
    app = create_app(app_settings=_settings(mode="offline"))
    with TestClient(app) as client:
        for origin in ("http://localhost:5173", "http://127.0.0.1:5173"):
            resp = client.options(
                "/api/sessions",
                headers={
                    "Origin": origin,
                    "Access-Control-Request-Method": "POST",
                    "Access-Control-Request-Headers": "content-type",
                },
            )
            assert resp.status_code == 200
            assert resp.headers["access-control-allow-origin"] == origin


def test_adk_state_wrapper_compatibility():
    from google.adk.sessions.state import State
    from paint_agent.tools.planning import estimate_rooms, remove_room, save_room, what_if_coats
    from paint_agent.tools import get_paint_details, select_paint

    backing, delta = {}, {}
    ctx = SimpleNamespace(state=State(value=backing, delta=delta))
    product = LocalCatalogAdapter().search("Matte").records[0].to_dict()
    assert select_paint(ctx, product)["status"] == "ok"
    assert get_paint_details(ctx)["status"] == "ok"
    assert save_room(ctx, "Living", 4, 3, 2.5, 2, 1, 2)["status"] == "ok"
    assert estimate_rooms(ctx)["total_cost"] == 60.0
    assert what_if_coats(ctx, "Living", 3)["litres"] == 9.0
    assert remove_room(ctx, "Living")["status"] == "ok"
    assert ctx.state.get("ROOMS") == {}


def test_compare_budget_and_colors_accept_catalog_record_keys():
    from paint_agent.tools.planning import compare_products, consult_colors, optimize_budget

    records = [r.to_dict() for r in LocalCatalogAdapter().list_all().records]
    compared = compare_products(records, wall_area_m2=30, coats=2)
    assert compared["status"] == "ok"
    by_name = {item["name"]: item for item in compared["products"]}
    matte = by_name["Sample Matte (Synthetic)"]
    gloss = by_name["Sample Gloss (Synthetic)"]
    assert (matte["litres"], matte["container_count"], matte["total_cost"]) == (6.0, 3, 60.0)
    assert (gloss["litres"], gloss["container_count"], gloss["total_cost"]) == (7.5, 3, 72.0)

    budget = optimize_budget(records, wall_area_m2=30, coats=2, budget=65)
    assert budget["status"] == "ok" and budget["feasible"] is True
    assert [p["name"] for p in budget["choices"]] == ["Sample Matte (Synthetic)"]

    colors = consult_colors(records, "blue")
    assert colors["status"] == "ok"
    assert [p["name"] for p in colors["choices"]] == ["Sample Gloss (Synthetic)"]

    assert compare_products([{"name": "Incomplete"}], 30, 2)["status"] == "error"


def test_chat_error_classification_and_key_redaction():
    class FakeApiError(Exception):
        def __init__(self, code, status, message):
            super().__init__(message)
            self.code = code
            self.status = status

    secret_key = "test-secret-key-xyz-12345"
    svc = InMemorySessionService()
    adk_client = LocalAdkClient(
        runtime_kind="gemini_api",
        api_key=secret_key,
        model="gemini-3.5-flash-lite",
        runner=SimpleNamespace(),
        session_service=svc,
    )
    app = create_app(
        app_settings=_settings(mode="gemini_api", google_api_key=secret_key),
        local_adk_client=adk_client,
    )

    cases = [
        (FakeApiError(429, "RESOURCE_EXHAUSTED", f"Please retry in 16.2s key={secret_key}"), 429, "retry in ~16s"),
        (FakeApiError(404, "NOT_FOUND", "model missing"), 502, "404"),
        (FakeApiError(401, "UNAUTHENTICATED", "bad key AIzaSyFakeExample123456"), 502, "GOOGLE_API_KEY"),
        (FakeApiError(400, "INVALID_ARGUMENT", "bad schema"), 502, "INVALID_ARGUMENT"),
        (FakeApiError(503, "UNAVAILABLE", "high demand"), 503, "temporarily unavailable"),
    ]
    with TestClient(app) as client:
        sid = client.post("/api/sessions").json()["session_id"]
        for exc, expected_status, expected_text in cases:
            async def boom(**_kwargs):
                raise exc
                yield  # pragma: no cover

            adk_client.runner.run_async = boom
            resp = client.post(f"/api/sessions/{sid}/chat", json={"message": "compare"})
            assert resp.status_code == expected_status
            detail = resp.json()["detail"]
            assert expected_text in detail
            assert secret_key not in detail
            assert "AIzaSyFakeExample123456" not in detail


def test_pooled_multiroom_aggregation_and_color_grouping():
    from backend.services.report_service import _report_lines
    from paint_agent.tools.planning import estimate_rooms, save_room
    from paint_agent.tools.session_tools import select_paint

    product = LocalCatalogAdapter().search("Matte").records[0].to_dict()
    ctx = SimpleNamespace(state={})
    assert select_paint(ctx, product)["status"] == "ok"
    assert save_room(ctx, "Living Room", 4, 3, 2.5, 2, 1, 2)["status"] == "ok"
    assert save_room(ctx, "Bedroom", 3, 3, 2.5, 1, 1, 2)["status"] == "ok"

    est = estimate_rooms(ctx)
    assert est["status"] == "ok"
    assert est["rounding_rule"] == "pooled_before_rounding"
    assert est["total_area_m2"] == 56.5
    assert est["total_painted_area_m2"] == 113.0
    assert est["litres"] == 11.3
    assert est["container_count"] == 5
    assert est["total_cost"] == 100.0
    assert len(est["groups"]) == 1

    # Individual room estimates are preserved.
    by_room = {r["name"]: r for r in est["room_estimates"]}
    assert by_room["Living Room"]["litres"] == 6.0
    assert by_room["Living Room"]["individual_container_count"] == 3
    assert by_room["Bedroom"]["litres"] == 5.3
    assert by_room["Bedroom"]["individual_container_count"] == 3

    # Rooms with different colors must round in separate pools.
    color_ctx = SimpleNamespace(state={})
    select_paint(color_ctx, product)
    save_room(color_ctx, "Living Room", 4, 3, 2.5, 2, 1, 2, color="white")
    save_room(color_ctx, "Bedroom", 3, 3, 2.5, 1, 1, 2, color="warm grey")
    split = estimate_rooms(color_ctx)
    assert len(split["groups"]) == 2
    assert split["litres"] == 11.3
    assert split["container_count"] == 6
    assert split["total_cost"] == 120.0

    # Incompatible product_id on a room is rejected explicitly.
    bad_ctx = SimpleNamespace(state={})
    select_paint(bad_ctx, product)
    save_room(bad_ctx, "Living Room", 4, 3, 2.5, 2, 1, 2, product_id="synthetic-sample-gloss")
    assert estimate_rooms(bad_ctx)["status"] == "error"

    # Parity across REST estimate, compare, budget, and PDF report lines.
    app = create_app(app_settings=_settings(mode="offline"))
    with TestClient(app) as client:
        sid = client.post("/api/sessions").json()["session_id"]
        client.post(f"/api/sessions/{sid}/products/select", json={"product_id": "synthetic-sample-matte"})
        client.post(f"/api/sessions/{sid}/rooms", json={
            "name": "Living Room", "length": 4, "width": 3, "height": 2.5,
            "windows": 2, "doors": 1, "coats": 2,
        })
        client.post(f"/api/sessions/{sid}/rooms", json={
            "name": "Bedroom", "length": 3, "width": 3, "height": 2.5,
            "windows": 1, "doors": 1, "coats": 2,
        })
        api_est = client.get(f"/api/sessions/{sid}/estimate").json()
        assert (api_est["total_area_m2"], api_est["litres"], api_est["container_count"], api_est["total_cost"]) == (56.5, 11.3, 5, 100.0)

        comp = client.post(f"/api/sessions/{sid}/compare", json={"product_ids": ["synthetic-sample-matte"]}).json()
        matte_cmp = comp["products"][0]
        assert (matte_cmp["litres"], matte_cmp["container_count"], matte_cmp["total_cost"]) == (11.3, 5, 100.0)

        budget_ok = client.post(f"/api/sessions/{sid}/budget", json={"budget": 100}).json()
        assert budget_ok["feasible"] is True
        assert budget_ok["choices"][0]["container_count"] == 5

        pdf_lines = "\n".join(_report_lines(api_est, product=product, mode_label="test", catalog_info={"source_label": "fixture"}))
        assert "56.50 m2" in pdf_lines
        assert "6.00 L" in pdf_lines and "5.30 L" in pdf_lines
        assert "11.30 L" in pdf_lines
        assert "Containers required: 5" in pdf_lines
        assert "100.00 TEST" in pdf_lines
        assert client.get(f"/api/sessions/{sid}/report.pdf").status_code == 200
