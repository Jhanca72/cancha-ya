"""Punto de entrada para `flask run` y `python run.py`."""

from pathlib import Path

from dotenv import load_dotenv

load_dotenv(dotenv_path=Path(__file__).resolve().with_name(".env"))

from canchaya import create_app


app = create_app()


if __name__ == "__main__":
    app.run(debug=app.config["DEBUG"])
