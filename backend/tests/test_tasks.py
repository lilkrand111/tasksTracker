import pytest

async def test_create_and_get_task(client, user1_headers, make_task):
    data = await make_task(user1_headers)
    assert data['title'] == 'задача'
    assert data['priority'] == 2
    assert data['is_done'] is False
    assert data['description'] == None
    assert data['project_id'] == None

    response = await client.get(f'/tasks/{data['id']}', headers=user1_headers)
    assert response.status_code == 200
    assert response.json() == data


async def test_update_task(client, user1_headers, make_task):
    data = await make_task(user1_headers)
    response = await client.put(f'/tasks/{data['id']}', json={'title': 'task1', 'description': 'test', 'priority': 4}, headers=user1_headers)
    assert response.status_code == 200
    data2 = response.json()
    assert data2['title'] == 'task1'
    assert data2['priority'] == 4
    assert data2['is_done'] is False
    assert data2['description'] == 'test'
    assert data2['project_id'] == None
    response = await client.get(f'/tasks/{data['id']}', headers=user1_headers)
    assert response.status_code == 200
    assert response.json() == data2


async def test_set_done(client, user1_headers, make_task):
    task = await make_task(user1_headers)
    assert task["is_done"] is False
    response = await client.patch(f'/tasks/{task['id']}/is_done', json={'is_done': True}, headers=user1_headers)
    assert response.status_code == 200
    updated_task = response.json()
    expected_task = {**task, "is_done": True}
    assert updated_task["is_done"] is True
    assert updated_task == expected_task
    response = await client.get(f'/tasks/{task['id']}', headers=user1_headers)
    assert response.status_code == 200
    assert response.json() == expected_task


async def test_delete_task(client, user1_headers, make_task):
    data = await make_task(user1_headers)
    response = await client.get(f'/tasks/{data['id']}', headers=user1_headers)
    assert response.status_code == 200
    response = await client.delete(f'/tasks/{data['id']}', headers=user1_headers)
    assert response.status_code == 204
    response = await client.get(f'/tasks/{data['id']}', headers=user1_headers)
    assert response.status_code == 404
    response = await client.delete(f'/tasks/{data['id']}', headers=user1_headers)
    assert response.status_code == 404


@pytest.mark.parametrize(
    "payload",
    [
        {"title": ""},
        {"title": "a" * 201},
        {"title": "test", "priority": 0},
        {"title": "test", "priority": 5},
        {"description": "test"},
        {"title": "test", "description": "a" * 1001},
    ],
    ids=[
        "empty-title",
        "title-too-long",
        "priority-too-low",
        "priority-too-high",
        "missing-title",
        "description-too-long",
    ],
)
async def test_create_task_invalid(client, user1_headers, payload):
    response = await client.post("/tasks", json=payload, headers=user1_headers)
    assert response.status_code == 422


@pytest.mark.parametrize(
    "method, suffix, body",
    [
        ("GET", "", None),
        ("PUT", "", {"title": "text"}),
        ("PATCH", "/is_done", {"is_done": True}),
        ("DELETE", "", None)
    ]
)
async def test_foreign_task(client, user1_headers, user2_headers, make_task, method, suffix, body):
    data1 = await make_task(user1_headers)
    response = await client.request(method, f"/tasks/{data1['id']}{suffix}", json=body, headers=user2_headers)
    assert response.status_code == 404
    response = await client.get(f'/tasks/{data1['id']}', headers=user1_headers)
    assert response.status_code == 200
    assert data1 == response.json()


async def test_task_not_found_and_bad_id(client, user1_headers):
    response = await client.get('/tasks/0',headers=user1_headers)
    assert response.status_code == 422
    response = await client.get('/tasks/99999', headers=user1_headers)
    assert response.status_code == 404