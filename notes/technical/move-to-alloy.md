For your architecture, I would actually remove the `Loki Docker logging driver` entirely and use `Grafana Alloy`.

Reasons:
- You avoid coupling container startup to Loki availability.
- You can still use docker compose logs.
- Alloy handles log collection and delivery.
- You don't need a Docker plugin.
- You can collect logs from FastAPI, PostgreSQL, Prometheus, Tempo and Grafana consistently.

This is also the approach used in Grafana's current Docker logging tutorials. See Grafana Loki Docker tutorial.

Step A: Remove the logging anchor
Delete:
x-logging: &default-logging
  driver: loki
  options:
    loki-url: "http://loki:3100/loki/api/v1/push"
    loki-external-labels: "service=fastapi,environment=production"


Also remove every:
logging: *default-logging


This includes the entries under:
- service-api
- prometheus
- tempo
- grafana

Docker will then use its default logging driver, unless you have configured a different daemon-wide default.

Step B: Add Grafana Alloy
Add this service to your Compose file:

  alloy:
    image: grafana/alloy:latest
    container_name: alloy
    command:
      - run
      - --server.http.listen-addr=0.0.0.0:12345
      - --storage.path=/var/lib/alloy/data
      - /etc/alloy/config.alloy
    volumes:
      - ./observability/alloy/config.alloy:/etc/alloy/config.alloy:ro
      - /var/lib/docker/containers:/var/lib/docker/containers:ro
      - /var/run/docker.sock:/var/run/docker.sock:ro
      - alloy_data:/var/lib/alloy/data
    ports:
      - "12345:12345"
    depends_on:
      loki:
        condition: service_healthy
    networks:
      - service-network
    restart: unless-stopped



The Docker socket gives Alloy access to container discovery and log collection.

Step C: Configure Alloy
Create:

observability/alloy/config.alloy

discovery.docker "containers" {
  host             = "unix:///var/run/docker.sock"
  refresh_interval = "5s"
}

discovery.relabel "containers" {
  targets = discovery.docker.containers.targets

  rule {
    source_labels = ["__meta_docker_container_name"]
    regex         = "/(.*)"
    target_label  = "container"
  }

  rule {
    source_labels = ["__meta_docker_container_label_com_docker_compose_service"]
    target_label  = "service"
  }

  rule {
    target_label = "environment"
    replacement  = "production"
  }
}

loki.source.docker "containers" {
  host       = "unix:///var/run/docker.sock"
  targets    = discovery.relabel.containers.output
  forward_to = [loki.write.local.receiver]
}

loki.write "local" {
  endpoint {
    url = "http://loki:3100/loki/api/v1/push"
  }
}



The configuration:
- Discovers Docker containers.
- Extracts container names.
- Extracts Docker Compose service names.
- Adds an environment label.
- Ships logs to Loki.

The service label means you can query individual services without creating a separate logging configuration for each container.

This uses Grafana's documented loki.source.docker and discovery.docker components.

Step D: Add the Alloy volume
At the bottom of Compose:
volumes:
  loki_data:
  grafana_data:
  tempo_data:
  alloy_data:


Step E: Restart the stack
docker compose down

docker compose up -d --build


Check:
docker compose ps
docker compose logs -f service-api
docker compose logs -f alloy


You should now be able to read local container logs normally while Alloy forwards them to Loki.

One correction to the Alloy Compose example: you do not need to mount /var/lib/docker/containers when using loki.source.docker; Docker API access through the socket is sufficient.

Also, pin Alloy to a specific version rather than using latest in production.
4. Verify everything in Grafana
Open Grafana Explore:

http://localhost:3000/explore

Select Loki and execute:
{service="service-api"}


For all containers:
{container=~".+"}


For application errors:
{service="service-api"}
| json
| level="ERROR"


Which approach should you choose?
Approach	My assessment
Loki Docker driver	Works, but introduces plugin dependency
Docker JSON logging + Alloy	Recommended
Python directly pushing to Loki	Avoid
My recommendation: use Docker's standard logging driver and Grafana Alloy.

It separates application logging from log transport, makes debugging considerably easier, and fits your existing FastAPI + Prometheus + Tempo + Loki architecture.
