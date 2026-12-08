ARG BASE_IMAGE=python:3.11.2-slim-bullseye
FROM ${BASE_IMAGE}
WORKDIR /opt/mass-crossing
COPY masscrossing/ masscrossing/
COPY examples/ examples/
RUN python -c 'import sys; assert sys.version_info[:3] == (3, 11, 2)' && python -m compileall -q masscrossing examples
CMD ["python", "-B", "-m", "examples"]
