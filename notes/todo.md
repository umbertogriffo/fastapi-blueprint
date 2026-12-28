# TODO
- Update to FastAPI `0.131.0`, so Pydantic serializes each item to JSON (on Rust) for max perf.
  - Just declare the response model - return type - https://fastapi.tiangolo.com/advanced/custom-response/#json-performance
- Try to replace the `docker_compose.py` with [just](https://github.com/casey/just)
- [Moving from Sync to Async in FastAPI with SQLModel - What you Need to Know](https://www.linkedin.com/pulse/moving-from-sync-async-fastapi-sqlmodelwhat-you-need-know-vertrees-eowtc/)
  - https://github.com/fastapi/fastapi/discussions/4302
  - https://www.youtube.com/watch?v=I8WiIXMDydw
  - https://www.youtube.com/watch?v=AtHEX76Wysw
- Test PostgreSQL easier with https://pypi.org/project/pytest-docker/
- Experiment Celery.
