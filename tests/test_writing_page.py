def _login_coachee(client):
    client.post("/login", data={"username": "ecb", "password": "test-admin-pw"})
    client.post(
        "/coach/coachee/add",
        data={"username": "writer", "password": "pass123", "name": "Writer", "contract": "", "safe_word": "RED",
              "task_unveil_time": "00:01", "task_freeze_time": "23:59", "timezone": "UTC"},
    )
    client.get("/logout")
    client.post("/login", data={"username": "writer", "password": "pass123"})


def test_writing_page_renders(client):
    _login_coachee(client)
    resp = client.get("/me/writing")
    assert resp.status_code == 200
    assert b"My Creative Collection" in resp.data


def test_writing_submit_then_view(client):
    _login_coachee(client)
    client.post("/me/writing/submit", data={"title": "T", "content": "hello", "work_type": "poem"})
    page = client.get("/me/writing")
    assert page.status_code == 200
