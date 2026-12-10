"""! @brief M33 원장에 대응하는 마지막 공개 24개 라이브러리와 204개 예제를 복원합니다. """
from contextlib import contextmanager
from io import BytesIO
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile


# v0.7.0의 SDK 전환을 반영한 M33 readiness와 같은 버전의 예제 입력입니다.
M33_EXAMPLE_BASELINE = "4c2400979576fc0d864fef2aabf47bb389c68e2a"


@contextmanager
def m33_example_snapshot(repository: Path):
    """! @brief 현재 검증기에 전달할 고정 라이브러리·SDK 잠금 파일을 임시 경로에 풉니다. """
    archive = subprocess.check_output(
        ["git", "archive", "--format=zip", M33_EXAMPLE_BASELINE,
         "libraries", "tools/ci/ncs-3.4.0.lock.json"], cwd=repository
    )
    with tempfile.TemporaryDirectory(prefix="m33-catalog-") as directory:
        with ZipFile(BytesIO(archive)) as files:
            files.extractall(directory)
        yield Path(directory)
