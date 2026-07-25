# Databricks notebook source
# MAGIC %md
# MAGIC # 00 - Data generator
# MAGIC Writes one small batch of Faker-generated JSON records per entity
# MAGIC (drivers / trips / vehicles) into the landing Volume, then exits.
# MAGIC This notebook is meant to be scheduled as the first task of the Job,
# MAGIC running every 1-2 minutes, so each run adds a bit of "new" data for
# MAGIC the Bronze Auto Loader tasks to pick up on their next run.

# COMMAND ----------

# MAGIC %pip install faker

# COMMAND ----------

import json
import os
import random
import time
import uuid
from datetime import datetime

from faker import Faker

fake = Faker()

LANDING_ROOT = "/Volumes/lakehouse/bronze/landing"
DATA_DIR = f"{LANDING_ROOT}/data"
CONTROL_DIR = f"{LANDING_ROOT}/_control"

DRIVER_IDS = [f"drv-{i:04d}" for i in range(30)]
VEHICLE_IDS = [f"veh-{i:04d}" for i in range(20)]

for d in (f"{DATA_DIR}/drivers", f"{DATA_DIR}/trips", f"{DATA_DIR}/vehicles", CONTROL_DIR):
    dbutils.fs.mkdirs(d)

# COMMAND ----------


def read_schema_version() -> str:
    path = os.path.join(CONTROL_DIR, "drivers_schema_version.txt")
    if os.path.exists(path):
        with open(path) as f:
            value = f.read().strip()
            return value or "1"
    return "1"


def write_json(entity: str, record: dict):
    out_dir = f"{DATA_DIR}/{entity}"
    fname = os.path.join(out_dir, f"{entity}_{int(time.time() * 1000)}_{uuid.uuid4().hex[:8]}.json")
    tmp_fname = fname + ".tmp"
    with open(tmp_fname, "w") as f:
        f.write(json.dumps(record) + "\n")
    os.rename(tmp_fname, fname)  # atomic move -> Auto Loader never reads a half-written file


def make_driver():
    record = {
        "id": random.choice(DRIVER_IDS),
        "name": fake.name(),
        "car_number": fake.license_plate(),
        "experience": fake.random_int(min=0, max=30),
        "rating": round(fake.pyfloat(min_value=1, max_value=5), 2),
    }
    if read_schema_version() == "2":
        record["phone"] = fake.phone_number()
    return record


def make_vehicle():
    return {
        "vehicle_id": random.choice(VEHICLE_IDS),
        "driver_id": random.choice(DRIVER_IDS),
        "make": fake.company(),
        "model": fake.word().capitalize(),
        "year": fake.random_int(min=2005, max=2026),
        "plate_number": fake.license_plate(),
        "mileage_km": fake.random_int(min=1000, max=300000),
    }


def make_trip():
    status = random.choices(["completed", "cancelled"], weights=[85, 15], k=1)[0]
    return {
        "trip_id": str(uuid.uuid4()),
        "driver_id": random.choice(DRIVER_IDS),
        "vehicle_id": random.choice(VEHICLE_IDS),
        "pickup_city": fake.city(),
        "dropoff_city": fake.city(),
        "distance_km": round(fake.pyfloat(min_value=1, max_value=80), 2),
        "fare_amount": round(fake.pyfloat(min_value=3, max_value=150), 2),
        "trip_ts": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
        "status": status,
    }


# COMMAND ----------

DRIVERS_PER_RUN = 5
VEHICLES_PER_RUN = 3
TRIPS_PER_RUN = 10

for _ in range(DRIVERS_PER_RUN):
    write_json("drivers", make_driver())

for _ in range(VEHICLES_PER_RUN):
    write_json("vehicles", make_vehicle())

for _ in range(TRIPS_PER_RUN):
    write_json("trips", make_trip())

print(f"Wrote {DRIVERS_PER_RUN} drivers, {VEHICLES_PER_RUN} vehicles, {TRIPS_PER_RUN} trips records")
print(f"Current drivers schema version: {read_schema_version()}")
