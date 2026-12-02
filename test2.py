import requests


url = 'https://api.fsgithub.com/users/NexicOne'
status = 0
def get_info(url):
    try:
        q = requests.get(url, timeout=5)
    except requests.exceptions.RequestException:
        return None
    global status
    status = q.status_code
    if q.status_code == 200:
        data = q.json()
        login = data['login']
        name = data.get('name') or 'не указано'
        repos = data['public_repos']
        return login, name, repos
    else:
        return None

q = get_info(url)
if q is not None:
    login, name, repos = q
    print(login)
    print(name)
    print(repos)
else:
    print(f"ошибка соединения: {status}")