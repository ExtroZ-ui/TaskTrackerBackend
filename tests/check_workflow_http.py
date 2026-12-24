"""Verify concurrent transitions on a temporary project via a running API."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from getpass import getpass
import json
import os
from threading import Barrier
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def request(base, path, method="GET", body=None, *, token=None, form=None):
    headers = {"Content-Type": "application/json"}
    data = json.dumps(body).encode("utf-8") if body is not None else None
    if form is not None:
        data = urlencode(form).encode("utf-8")
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    if token:
        headers["Authorization"] = "Bearer " + token
    msg = Request(base + path, data=data, method=method, headers=headers)
    try:
        response = urlopen(msg, timeout=10)
    except HTTPError as error:
        response = error
    with response:
        raw = response.read()
        return response.status, json.loads(raw) if raw else None


def simultaneous(call, path, body):
    gate = Barrier(2)

    def run():
        gate.wait(timeout=5)
        return call(path, "POST", body)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = [pool.submit(run) for _ in range(2)]
        replies = [future.result(timeout=12) for future in results]
    assert sorted(code for code, _ in replies) == [200, 409], replies


def check(base, token):
    def call(path, method="GET", body=None):
        return request(base, path, method, body, token=token)

    code, profile = call("/auth/me")
    assert code == 200 and profile["role"] in {"manager", "admin"}, profile
    manager_id = profile["user_id"]
    code, project = call("/projects/", "POST", {"name": "Проверка параллельного изменения"})
    assert code == 201, project
    project_id = project["project_id"]
    task_path = None
    try:
        code, task = call("/tasks/", "POST", {
            "title": "Проверка статуса", "project_id": project_id,
            "due_on": "2030-01-15",
        })
        assert code == 201, task
        task_path = f"/tasks/{task['task_id']}"
        transition = {"expected_status": "new", "status_code": "in_progress"}
        invalid, problem = call(task_path + "/transition", "POST", transition)
        assert invalid == 400 and problem["field"] == "assignee_id"
        body = {"expected_assignee_id": None, "assignee_id": manager_id}
        simultaneous(call, task_path + "/reassign", body)
        simultaneous(call, task_path + "/transition", transition)
        assert call(task_path)[1]["status_code"] == "in_progress"
        code, history = call(task_path + "/history")
        assert code == 200 and [(item["kind"], item["new_value"]) for item in history] == [
            ("status", "in_progress"), ("assignee", str(manager_id)),
        ], history
        print("Each parallel pair returned HTTP 200 + 409; one status event and one assignee event.")
    finally:
        if task_path:
            assert call(task_path, "DELETE")[0] == 204
        assert call(f"/projects/{project_id}", "DELETE")[0] == 204


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--email", required=True)
    args = parser.parse_args()
    base = args.url.rstrip("/")
    password = os.getenv("TASK_TRACKER_TEST_PASSWORD") or getpass("Пароль: ")
    code, result = request(base, "/auth/login", "POST", form={"username": args.email, "password": password})
    assert code == 200, result
    check(base, result["access_token"])
