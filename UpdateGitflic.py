import json
from libs.logger_config import logger
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from models import GitflicFile
from bs4 import BeautifulSoup
from config import GITFLIC_TOKEN, GITFLIC_FILE
import requests
import os
import zipfile
import shutil
import subprocess
import yaml
import time
from tqdm import tqdm  

class Gitflic:
    def __init__(self):
        self.token = GITFLIC_TOKEN
        self.headers = {
            "Authorization": f"token {self.token}",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.3"
        }
        self.version = self.get_update_version()
        self.download_dir = os.path.join(os.getcwd(), 'download')
        self.archive_path = os.path.join(self.download_dir, f'{self.version}.zip')
        self.extracted_path = 'extracted'
        self.jar_file_name = 'gitflic.jar'
        self.build_context_path = 'docker_build_context'
        self.version_jdk = 'openjdk:23-slim'
        self.dockerfile_content = f'''
FROM {self.version_jdk}

RUN apt-get update && \\
    apt-get install -y \\
    fonts-freefont-ttf \\
    libudev1 \\
    openssh-client && \\
    apt-get clean && \\
    rm -rf /var/lib/apt/lists/*

RUN mkdir -p /opt/gitflic 
COPY gitflic.jar /opt/gitflic/
WORKDIR /opt/gitflic/
RUN mkdir cert && mkdir config && cd cert && ssh-keygen -f key.pem -m pem -q -N ""
CMD ["java", "-jar", "gitflic.jar", "--spring.config.additional-location=file:config/"]
'''.strip()
        self.image_name = f'{self.version}-gitflic'
        self.volumes = [
            './gitflic/data/repo:/var/tmp/gitflic/repo',
            './gitflic/data/img:/var/tmp/gitflic/img',
            './gitflic/data/releases:/var/tmp/gitflic/releases',
            './gitflic/data/cicd:/var/tmp/gitflic/cicd',
            './gitflic/data/log:/var/tmp/gitflic/log',
            './var/gitflic/registry/:/var/gitflic/registry/',
            './gitflic/config/application.properties:/opt/gitflic/config/application.properties'
        ]
        self.chrome_driver_path = os.getenv('CHROME_DRIVER_PATH', "/path/to/chromedriver")

    def get_current_version_from_file(self) -> str:
        try:
            if not os.path.exists(GITFLIC_FILE):
                logger.warning(f"File {GITFLIC_FILE} does not exist. Initializing with version 0.0.0.")
                self.set_current_version_to_file("0.0.0")
                return "0.0.0"
            
            with open(GITFLIC_FILE, 'r') as file:
                parsed = json.load(file)
            if parsed:
                return GitflicFile(**parsed).ver
        except json.JSONDecodeError as e:
            logger.error(f"Can't parse file and get current version: {GITFLIC_FILE}\nError: {e}")
            logger.warning(f"Initializing {GITFLIC_FILE} with version 0.0.0.")
            self.set_current_version_to_file("0.0.0")
            return "0.0.0"
        except Exception as e:
            logger.error(f"Can't parse file and get current version: {GITFLIC_FILE}\nError: {e}")
        return "0.0.0"

    def is_latest_version(self, latest_version=None) -> bool:
        current_version = self.get_current_version_from_file()
        logger.info(f"Current version: {current_version}")
        if latest_version is None:
            latest_version = self.get_update_version()
        return current_version == latest_version

    def set_current_version_to_file(self, version: str):
        try:
            parsed = GitflicFile(ver=version)
            with open(GITFLIC_FILE, "w") as text_file:
                text_file.write(json.dumps(parsed.dict()))
        except Exception as e:
            logger.error(f"Can't set current version: {GITFLIC_FILE}\nError: {e}")

    def get_update_version(self) -> str:
        url = "https://gitflic.ru/project/gitflic/gitflic"
        response = requests.get(url, headers=self.headers)
        if response.status_code != 200:
            logger.error(f"Error {response.status_code} accessing the versions page")
            return "0.0.0"
        soup = BeautifulSoup(response.text, 'html.parser')
        version_tag = soup.find('a', class_='text-muted text-truncate')
        if version_tag:
            version = version_tag.text.strip().lstrip('v')
            return version
        else:
            logger.error("Could not find version on page.")
            return "0.0.0"

    def download_latest_version(self):
        try:
            if not os.path.exists(self.download_dir):
                os.makedirs(self.download_dir)

            latest_version_url = 'https://gitflic.ru/project/gitflic/gitflic/release/latest'
            response = requests.get(latest_version_url, headers=self.headers)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')
            download_link_tag = soup.find('a', class_='font-weight-bold')
            if download_link_tag:
                download_url = download_link_tag['href']
                full_download_url = f'https://gitflic.ru{download_url}'
                logger.info(f"Download link: {full_download_url}")
                head_response = requests.head(full_download_url, headers=self.headers)
                head_response.raise_for_status()
                download_response = requests.get(full_download_url, headers=self.headers, stream=True)
                download_response.raise_for_status()
                downloaded_size = 0
                total_size = int(download_response.headers.get('content-length', 0))
                block_size = 1024
                with open(self.archive_path, 'wb') as file:
                    for data in tqdm(download_response.iter_content(chunk_size=block_size), total=total_size // block_size, unit='KB', unit_scale=True, desc="Downloading"):
                        file.write(data)
                        downloaded_size += len(data)
                if downloaded_size < total_size:
                    logger.error(f"Error: The file was not fully downloaded. Uploaded {downloaded_size} bytes from {total_size}.")
                    os.remove(self.archive_path)
                    return None
                else:
                    logger.info(f"The current version of the program was successfully downloaded and saved as '{self.archive_path}'.")
                    return self.archive_path
            else:
                logger.error("Download link not found.")
                return None
        except Exception as e:
            logger.error(f"There was an error while downloading: {e}")
            return None

    def prepare_files(self):
        if not os.path.exists(self.extracted_path):
            os.makedirs(self.extracted_path)

        if not zipfile.is_zipfile(self.archive_path):
            logger.error(f"The file {self.archive_path} is not a valid ZIP file.")
            return

        with zipfile.ZipFile(self.archive_path, 'r') as zip_ref:
            zip_ref.extractall(self.extracted_path)

        dockerfile_path = os.path.join(self.extracted_path, 'Dockerfile')
        with open(dockerfile_path, 'w') as f:
            f.write(self.dockerfile_content)

    def prepare_build_context(self):
        if os.path.exists(self.build_context_path):
            shutil.rmtree(self.build_context_path)
        shutil.copytree(self.extracted_path, self.build_context_path)

    def build_docker_image(self):
        if not self.check_docker_installed():
            logger.error("Docker is not installed or not accessible.")
            return None

        self.prepare_docker_compose()
        try:
            subprocess.run(['sudo','docker', 'build', '-t', self.image_name, self.build_context_path], check=True)
            shutil.rmtree(self.extracted_path, ignore_errors=True)
            shutil.rmtree(self.build_context_path, ignore_errors=True)
            logger.info(f'Docker image {self.image_name} built successfully')
            return True
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to build Docker image: {e}")
            return None

    def check_docker_installed(self) -> bool:
        try:
            result = subprocess.run(['docker', '--version'], capture_output=True, text=True, check=True)
            logger.info(f"Docker version: {result.stdout.strip()}")
            return True
        except subprocess.CalledProcessError:
            logger.error("Docker is not installed or not accessible.")
            return False

    def prepare_docker_compose(self):
        if not os.path.exists(self.extracted_path):
            os.makedirs(self.extracted_path)

        docker_compose_content = {
            'version': '3',
            'services': {
                'gitflic': {
                    'image': self.image_name,
                    'container_name': f'{self.version}-gitflic',
                    'volumes': self.volumes,
                    'command': ["java", "-jar", "gitflic.jar", "--spring.config.additional-location=file:config/"]
                }
            }
        }

        compose_path = os.path.join(self.extracted_path, 'docker-compose.yml')
        with open(compose_path, 'w') as f:
            yaml.dump(docker_compose_content, f, default_flow_style=False)

    def run_container(self):
        if not self.check_docker_installed():
            logger.error("Docker is not installed or not accessible.")
            return None

        try:
            subprocess.run(['sudo','docker-compose', 'up', '-d'], cwd=self.extracted_path, check=True)
            logger.info(f'Container started with volumes: {self.volumes}')
            return True
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to start container: {e}")
            return None


if __name__ == "__main__":
    box = Gitflic()
    logger.info(box.is_latest_version())
    latest_version = box.get_update_version()
    logger.info(latest_version)
    archive_path = box.download_latest_version()
    if archive_path:
        box.prepare_files()
        box.prepare_build_context()
        if box.build_docker_image():
            box.run_container()
        else:
            logger.error("Failed to build Docker image.")
    else:
        logger.error("Failed to download the latest version.")