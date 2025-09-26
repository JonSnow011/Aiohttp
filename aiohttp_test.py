import aiohttp
import asyncio
import json

HOST = 'http://127.0.0.1:5000'


async def test_api():
    async with aiohttp.ClientSession() as session:
        print("Testing Aiohttp Advertisement API...")

        print("\n1. Creating advertisement:")
        post_data = {
            'title': 'Selling an aquarium fish',
            'description': 'Guppi fish, really cute',
            'owner': 'Mike'
        }

        async with session.post(f'{HOST}/advertisements', json=post_data) as response:
            print(f"Status: {response.status}")
            print(await response.json())

        print("\n2. Getting all advertisements:")
        async with session.get(f'{HOST}/advertisements') as response:
            print(f"Status: {response.status}")
            print(await response.json())

        print("\n3. Getting advertisement by ID:")
        async with session.get(f'{HOST}/advertisements/1') as response:
            print(f"Status: {response.status}")
            print(await response.json())

        print("\n4. Updating advertisement:")
        update_data = {
            'title': 'Selling an aquarium fish UPDATED',
            'description': 'Guppi fish, really cute - PRICE REDUCED'
        }

        async with session.put(f'{HOST}/advertisements/1', json=update_data) as response:
            print(f"Status: {response.status}")
            print(await response.json())

        print("\n5. Deleting advertisement:")
        async with session.delete(f'{HOST}/advertisements/1') as response:
            print(f"Status: {response.status}")
            print(await response.json())

        print("\n6. Final check (all advertisements):")
        async with session.get(f'{HOST}/advertisements') as response:
            print(f"Status: {response.status}")
            print(await response.json())


if __name__ == '__main__':
    asyncio.run(test_api())