"""Verify concurrent transitions on a temporary project via a running API."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from threading import Barrier
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def request(base, path, method="GET", body=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    msg = Request(base + path, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        response = urlopen(msg, timeout=10)
    except HTTPError as error:
        response = error
    with response:
        raw = response.read()
        return response.status, json.loads(raw) if raw else None


def simultaneous(base, path, body):
    gate = Barrier(2)

    def run():
        gate.wait(timeout=5)
        return request(base, path, "POST", body)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = [pool.submit(run) for _ in range(2)]
        replies = [future.result(timeout=12) for future in results]
    assert sorted(code for code, _ in replies) == [200, 409], replies


def check(base, manager_id):
    code, project = request(base, "/projects/", "POST", {"name": "Проверка параллельного изменения", "manager_id": manager_id})
    assert code == 201, project
    project_id = project["project_id"]
    task_path = None
    try:
        code, task = request(base, "/tasks/", "POST", {
            "title": "Проверка статуса", "project_id": project_id, "author_id": manager_id,
            "due_on": "2030-01-15",
        })
        assert code == 201, task
        task_path = f"/tasks/{task['task_id']}"
        transition = {"expected_status": "new", "status_code": "in_progress"}
        invalid, problem = request(base, task_path + "/transition", "POST", transition)
        assert invalid == 400 and problem["field"] == "assignee_id"
        body = {"expected_assignee_id": None, "assignee_id": manager_id}
        simultaneous(base, task_path + "/reassign", body)
        simultaneous(base, task_path + "/transition", transition)
        assert request(base, task_path)[1]["status_code"] == "in_progress"
        code, history = request(base, task_path + "/history")
        assert code == 200 and [(item["kind"], item["new_value"]) for item in history] == [
            ("status", "in_progress"), ("assignee", str(manager_id)),
        ], history
        print("Each parallel pair returned HTTP 200 + 409; one status event and one assignee event.")
    finally:
        if task_path:
            assert request(base, task_path, "DELETE")[0] == 204
        assert request(base, f"/projects/{project_id}", "DELETE")[0] == 204


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--manager-id", type=int, required=True)
    args = parser.parse_args()
    check(args.url.rstrip("/"), args.manager_id)
