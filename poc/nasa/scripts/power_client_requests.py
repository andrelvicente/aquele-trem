import os
import json
import logging
from typing import List, Literal
import requests

logging.basicConfig(level=logging.INFO, format="%(levelname)s - %(message)s")

class PowerDataFetcher:
    BASE_URL = "https://power.larc.nasa.gov/api/temporal"

    def __init__(
        self,
        latitude: float,
        longitude: float,
        start_date: str,
        end_date: str,
        parameters: List[str],
        community: str = "AG",
        temporal: Literal["daily", "hourly", "monthly"] = "daily",
        spatial: Literal["point", "regional"] = "point",
        output_format: Literal["JSON", "CSV"] = "JSON",
        output_dir: str = "power_output"
    ):
        self.latitude = latitude
        self.longitude = longitude
        self.start_date = start_date
        self.end_date = end_date
        self.parameters = parameters
        self.community = community
        self.temporal = temporal
        self.spatial = spatial
        self.output_format = output_format.upper()
        self.output_dir = output_dir

        os.makedirs(self.output_dir, exist_ok=True)

    def fetch(self) -> dict:
        url = f"{self.BASE_URL}/{self.temporal}/{self.spatial}"
        params = {
            "community": self.community,
            "parameters": ",".join(self.parameters),
            "start": self.start_date,
            "end": self.end_date,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "format": self.output_format
        }

        try:
            logging.info(f"Requesting data from POWER API for ({self.latitude}, {self.longitude})...")
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
        except requests.RequestException as e:
            logging.error(f"API request failed: {e}")
            raise

        filename = (
            f"power_lat{self.latitude}_lon{self.longitude}_"
            f"{self.temporal}_{self.start_date}_{self.end_date}.{self.output_format.lower()}"
        )
        filepath = os.path.join(self.output_dir, filename)

        if self.output_format == "CSV":
            with open(filepath, "wb") as f:
                f.write(response.content)
        else:
            data = response.json()
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            return data

        logging.info(f"Data saved to: {filepath}")
        return {}

if __name__ == "__main__":
    fetcher = PowerDataFetcher(
        latitude=-18.9189,
        longitude=-48.2769,
        start_date="20250719",
        end_date="20250726",
        parameters=["T2M", "PRECTOTCORR", "WS10M"],
        temporal="hourly",
    )
    result = fetcher.fetch()
