from UpdateGitflic import Gitflic
from libs.logger_config import logger

box=Gitflic()
logger.info(box.is_latest_version())
latest_version = box.get_update_version()
logger.info(box.set_current_version_to_file(latest_version))
logger.info(box.download_latest_version())
logger.info(box.prepare_files())
logger.info(box.prepare_build_context())
logger.info(box.build_docker_image())
logger.info(box.prepare_docker_compose())
logger.info(box.run_container())
