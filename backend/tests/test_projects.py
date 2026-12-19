import pytest


async def test_create_and_get_project(client, user1_headers, make_project):
    data = await make_project(user1_headers)
    assert data['name'] == 'проект'
    assert data['description'] == None

    response = await client.get(f'/projects/{data['id']}', headers=user1_headers)
    assert response.status_code == 200
    assert response.json() == data

    response = await client.get('/projects', headers=user1_headers)
    assert response.status_code == 200
    assert response.json() == [data]


async def test_update_project(client, user1_headers, make_project):
    data = await make_project(user1_headers)
    response = await client.put(f'/projects/{data['id']}', json={'name': 'project1', 'description': 'test'}, headers=user1_headers)
    assert response.status_code == 200
    data2 = response.json()
    assert data2['id'] == data['id']
    assert data2['name'] == 'project1'
    assert data2['description'] == 'test'
    response = await client.get(f'/projects/{data['id']}', headers=user1_headers)
    assert response.status_code == 200
    assert response.json() == data2


async def test_delete_project(client, user1_headers, make_project):
    data = await make_project(user1_headers)
    response = await client.get(f'/projects/{data['id']}', headers=user1_headers)
    assert response.status_code == 200
    response = await client.delete(f'/projects/{data['id']}', headers=user1_headers)
    assert response.status_code == 204
    response = await client.get(f'/projects/{data['id']}', headers=user1_headers)
    assert response.status_code == 404
    response = await client.delete(f'/projects/{data['id']}', headers=user1_headers)
    assert response.status_code == 404


async def test_list_projects(client, user1_headers, user2_headers, make_project):
    project1 = await make_project(user1_headers, name='test')
    project2 = await make_project(user1_headers, name='project2')
    await make_project(user2_headers, name='project1')
    project3 = await make_project(user1_headers, name='project3')
    project4 = await make_project(user1_headers, name='project4')

    response = await client.get('/projects', headers=user1_headers)
    assert response.status_code == 200
    assert response.json() == [project1, project2, project3, project4]

    params = {'search': 'ProJ', 'limit': 1, 'offset': 1}
    response = await client.get('/projects', params=params, headers=user1_headers)
    assert response.status_code == 200
    assert response.json() == [project3]


@pytest.mark.parametrize(
    "method, body",
    [
        ("GET", None),
        ("PUT", {"name": "test"}),
        ("DELETE", None),
    ],
)
async def test_foreign_project(client, user1_headers, user2_headers, make_project, method, body):
    data1 = await make_project(user1_headers)
    response = await client.request(method, f"/projects/{data1['id']}", json=body, headers=user2_headers)
    assert response.status_code == 404
    response = await client.get(f'/projects/{data1['id']}', headers=user1_headers)
    assert response.status_code == 200
    assert data1 == response.json()


async def test_create_task_in_foreign_project(client, user1_headers, user2_headers, make_project):
    project = await make_project(user2_headers)
    response = await client.post('/tasks', json={'title': 'task1', 'project_id': project['id']}, headers=user1_headers)
    assert response.status_code == 404
    response = await client.get('/tasks', headers=user1_headers)
    assert response.status_code == 200
    assert response.json() == []


async def test_move_to_foreign_project(client, user1_headers, user2_headers, make_project, make_task):
    project1 = await make_project(user1_headers)
    project2 = await make_project(user2_headers)
    task = await make_task(user1_headers, project_id=project1['id'])
    response = await client.put(f'/tasks/{task['id']}', json={'title': 'task1', 'project_id': project2['id']}, headers=user1_headers)
    assert response.status_code == 404
    response = await client.get(f'/tasks/{task['id']}', headers=user1_headers)
    assert response.status_code == 200
    assert response.json() == task


async def test_filter_by_project(client, user1_headers, user2_headers, make_project, make_task):
    project1 = await make_project(user1_headers, name='project1')
    project2 = await make_project(user1_headers, name='project2')
    project3 = await make_project(user2_headers, name='project3')
    task = await make_task(user1_headers, project_id=project1['id'])
    await make_task(user1_headers, project_id=project2['id'])
    await make_task(user1_headers)

    response = await client.get('/tasks', params={'project_id': project1['id']}, headers=user1_headers)
    assert response.status_code == 200
    assert response.json() == [task]

    response = await client.get('/tasks', params={'project_id': project3['id']}, headers=user1_headers)
    assert response.status_code == 404


async def test_delete_project_cascades(client, user1_headers, make_project, make_task):
    project = await make_project(user1_headers)
    task1 = await make_task(user1_headers, project_id=project['id'])
    task2 = await make_task(user1_headers, project_id=project['id'])
    task3 = await make_task(user1_headers)

    response = await client.delete(f'/projects/{project['id']}', headers=user1_headers)
    assert response.status_code == 204
    response = await client.get(f'/tasks/{task1['id']}', headers=user1_headers)
    assert response.status_code == 404
    response = await client.get(f'/tasks/{task2['id']}', headers=user1_headers)
    assert response.status_code == 404
    response = await client.get(f'/tasks/{task3['id']}', headers=user1_headers)
    assert response.status_code == 200
    assert response.json() == task3
