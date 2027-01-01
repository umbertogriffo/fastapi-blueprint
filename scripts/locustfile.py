"""
Locust load testing script for the FastAPI application.

Usage:

API_KEY="your-secret-api-key-here" uvx --from locust locust \
  -f scripts/locustfile.py \
  --headless \
  --users 10 \
  --spawn-rate 1 \
  -H http://localhost:8080

Task weights: @task(10) means that task is 10 times more likely than a task with weight 1.
Here, reading all users is the most frequent action.
"""

import os

from locust import HttpUser, between, task


class UsersUser(HttpUser):
    # Each user waits 1–5 seconds between tasks
    wait_time = between(1, 5)

    def on_start(self):
        self.client.headers.update(
            {"Authorization": os.getenv("API_KEY", "your-secret-api-key-here")}
        )

    @task(10)
    def read_users(self):
        self.client.get("/users/", name="/users/")

    @task(5)
    def read_current_user(self):
        self.client.get("/users/me", name="/users/me")

    @task(5)
    def read_user(self):
        self.client.get("/users/TestUser", name="/users/{name}")

    @task(3)
    def create_user(self):
        self.client.post(
            "/users/",
            json={"name": "LocustUser"},
            name="/users/",
        )

    @task(3)
    def create_user_with_check(self):
        self.client.post(
            "/users/check",
            json={"name": "LocustUser"},
            name="/users/check",
        )

    @task()
    def users_error_test(self):
        self.client.get("/users/error/test", name="/users/error/test")
