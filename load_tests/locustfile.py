"""
Load testing with Locust
Usage: locust -f load_tests/locustfile.py --host=http://localhost:5000
"""
from locust import HttpUser, task, between


class P6ProvisionerUser(HttpUser):
    wait_time = between(1, 3)
    
    def on_start(self):
        """Login before running tasks"""
        response = self.client.post("/api/auth/login", json={
            "username": "testuser",
            "password": "testpass"
        })
        if response.status_code == 200:
            self.token = response.json()["access_token"]
            self.client.headers = {"Authorization": f"Bearer {self.token}"}
    
    @task(3)
    def list_environments(self):
        """List environments - most common operation"""
        self.client.get("/api/environments")
    
    @task(2)
    def get_environment(self):
        """Get environment details"""
        # Assuming environment ID 1 exists
        self.client.get("/api/environments/1")
    
    @task(1)
    def list_tasks(self):
        """List tasks"""
        self.client.get("/api/tasks")
    
    @task(1)
    def health_check(self):
        """Health check"""
        self.client.get("/api/health")

