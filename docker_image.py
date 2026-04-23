import zipfile
import os
import shutil
import subprocess

archive_path = '/home/bebra/gitlab/Update-gitfluc/3.2.0.zip'  
extracted_path = 'extracted'
jar_file_name = 'gitflic.jar'  
dockerfile_content = '''
FROM openjdk:11-jre-slim
COPY {} /app.jar
ENTRYPOINT ["java", "-jar", "/app.jar"]
'''

if not os.path.exists(extracted_path):
    os.makedirs(extracted_path)

with zipfile.ZipFile(archive_path, 'r') as zip_ref:
    zip_ref.extractall(extracted_path)

dockerfile_path = os.path.join(extracted_path, 'Dockerfile')
with open(dockerfile_path, 'w') as f:
    f.write(dockerfile_content.format(jar_file_name))

build_context_path = 'docker_build_context'
if os.path.exists(build_context_path):
    shutil.rmtree(build_context_path)
shutil.copytree(extracted_path, build_context_path)

image_name = 'gitflic-image'  
subprocess.run(['sudo', 'docker', 'build', '-t', image_name, build_context_path])

shutil.rmtree(extracted_path)
shutil.rmtree(build_context_path)

print(f'Docker image {image_name} built successfully')





