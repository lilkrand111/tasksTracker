import pytest


async def test_list_only_own_tasks(client, user1_headers, user2_headers, make_task):
    task1 = await make_task(user1_headers, title='task1')
    await make_task(user2_headers, title='task2')
    task3 = await make_task(user1_headers, title='task3')

    response = await client.get('/tasks', headers=user1_headers)
    assert response.status_code == 200
    assert response.json() == [task1, task3]


async def test_pagination(client, user1_headers, make_task):
    tasks = []
    for i in range(25):
        task = await make_task(user1_headers, title=f'task{i}')
        tasks.append(task)

    response = await client.get('/tasks', headers=user1_headers)
    assert response.status_code == 200
    assert response.json() == tasks[:20]

    for offset in [0, 10, 20]:
        response = await client.get('/tasks', params={'limit': 10, 'offset': offset}, headers=user1_headers)
        assert response.status_code == 200
        assert response.json() == tasks[offset:offset + 10]


@pytest.mark.parametrize(
    "params",
    [
        {"limit": 0},
        {"limit": 101},
        {"offset": -1},
        {"priority": 0},
        {"priority": 5},
        {"search": ""},
        {"search": "a" * 201},
    ],
    ids=[
        "limit-too-low",
        "limit-too-high",
        "negative-offset",
        "priority-too-low",
        "priority-too-high",
        "empty-search",
        "search-too-long",
    ],
)
async def test_list_invalid_params(client, user1_headers, params):
    response = await client.get("/tasks", params=params, headers=user1_headers)
    assert response.status_code == 422


async def test_filter_priority_and_is_done(client, user1_headers, make_task):
    task1 = await make_task(user1_headers, priority=1)
    task2 = await make_task(user1_headers, priority=4)
    response = await client.patch(f'/tasks/{task2['id']}/is_done', json={'is_done': True}, headers=user1_headers)
    assert response.status_code == 200
    updated_task = response.json()
    expected_task = {**task2, "is_done": True}
    assert updated_task["is_done"] is True
    assert updated_task == expected_task

    response = await client.get('/tasks', params={'priority': 1}, headers=user1_headers)
    assert response.status_code == 200
    assert response.json() == [task1]

    response = await client.get('/tasks', params={'is_done': True}, headers=user1_headers)
    assert response.status_code == 200
    assert response.json() == [expected_task]

    response = await client.get('/tasks', params={'is_done': False}, headers=user1_headers)
    assert response.status_code == 200
    assert response.json() == [task1]


async def test_search(client, user1_headers, make_task):
    task1 = await make_task(user1_headers, title='buy milk')
    task2 = await make_task(user1_headers, title='100%')
    await make_task(user1_headers, title='test', description='buy milk')

    response = await client.get('/tasks', params={'search': 'BuY'}, headers=user1_headers)
    assert response.status_code == 200
    assert response.json() == [task1]

    response = await client.get('/tasks', params={'search': '%'}, headers=user1_headers)
    assert response.status_code == 200
    assert response.json() == [task2]


async def test_filters_combined(client, user1_headers, make_task):
    task1 = await make_task(user1_headers, title='buy milk', priority=1)
    await make_task(user1_headers, title='buy bread', priority=2)
    await make_task(user1_headers, title='test', priority=1)
    task2 = await make_task(user1_headers, title='buy water', priority=1)
    response = await client.patch(f'/tasks/{task2['id']}/is_done', json={'is_done': True}, headers=user1_headers)
    assert response.status_code == 200

    params = {'priority': 1, 'is_done': False, 'search': 'buy'}
    response = await client.get('/tasks', params=params, headers=user1_headers)
    assert response.status_code == 200
    assert response.json() == [task1]
