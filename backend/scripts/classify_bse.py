import io
import re
import zipfile
import requests
from app.db.session import SessionLocal
from app.services.bse_classification import classify_bse

URL = "https://www.bseindia.com/downloads/Help/file/scrip.zip"


def main():
    response = requests.get(URL, timeout=60, headers={"User-Agent": "Mozilla/5.0"})
    response.raise_for_status()
    archive = zipfile.ZipFile(io.BytesIO(response.content))
    matches = [name for name in archive.namelist() if re.search(r"BSE_EQ_SCRIP_\d{8}\.csv$", name, re.I)]
    if len(matches) != 1:
        raise ValueError("Expected exactly one BSE equity security master in the archive")
    name = matches[0]
    text = archive.read(name).decode("utf-8-sig")
    with SessionLocal() as db:
        print({"source_file": name, **classify_bse(db, text, f"BSE official SCRIP.ZIP: {name}" )})


if __name__ == "__main__":
    main()
