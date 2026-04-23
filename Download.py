import requests
import time
import json
import os
import tqdm
from bs4 import BeautifulSoup
from clint.textui import progress



latest_release_url = 'https://gitflic.ru/project/gitflic/gitflic/release/latest'
token = "36ee822a-2097-4979-a59e-cad2db8b58da"

headers = {"Authorization": f"token {token}"}
response = requests.get(latest_release_url,headers=headers)
response.raise_for_status()

soup = BeautifulSoup(response.text, 'html.parser')

download_link_tag = soup.find('a', class_='font-weight-bold') 

if download_link_tag:
    download_url = download_link_tag['href']
    full_download_url = f'https://gitflic.ru{download_url}'
    print("Ссылка на скачивание:", full_download_url)

    download_response = requests.get(full_download_url,headers=headers)
    download_response.raise_for_status()  
    with open('latest_release.zip', 'wb') as file:
        file.write(download_response.content)
        total_length = int(download_response.headers.get('content-length'))
        for chunk in progress.bar(download_response.iter_content(chunk_size=1024), expected_size=(total_length/1024) + 1): 
            if chunk:
                file.write(chunk)
                file.flush()
    print("Актуальная версия программы успешно скачана и сохранена как 'latest_release.zip'.")
else:
    print("Ссылка на скачивание не найдена.")
