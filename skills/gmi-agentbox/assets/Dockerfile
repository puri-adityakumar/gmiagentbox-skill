FROM mcr.microsoft.com/playwright/python:v1.64.1-noble

USER root
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates openbox python3-tk python3-venv scrot x11-utils xauth xdotool xvfb \
    && rm -rf /var/lib/apt/lists/* \
    && python3 -m venv /opt/agentbox-qa \
    && /opt/agentbox-qa/bin/pip install --no-cache-dir playwright==1.64.1

ENV PATH="/opt/agentbox-qa/bin:${PATH}"
WORKDIR /home/pwuser
USER pwuser
