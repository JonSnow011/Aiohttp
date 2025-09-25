import requests

HOST = 'http://127.0.0.1:5000'  # Исправлено с 8000 на 5000


def post():
    post_data = {
        'title': 'Selling an aquarium fish',
        'description': 'Guppi fish, really cute',
        'owner': 'Mike'
    }
    response = requests.post(f'{HOST}/advertisements', json=post_data)
    print(response.json())


def get():
    response = requests.get(f'{HOST}/advertisements/1')  # Исправлено advertisement на advertisements
    print(response.json())


def delete():
    response = requests.delete(f'{HOST}/advertisements/1')
    print(response.json())


# Добавьте вызов функций для тестирования
if __name__ == '__main__':
    print("Testing API...")

    print("\n1. Creating advertisement:")
    post()

    print("\n2. Getting advertisement:")
    get()

    print("\n3. Deleting advertisement:")
    delete()