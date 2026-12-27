FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
# Named, non-login image identities selected only by Scenario 2 Compose.
RUN groupadd -g 21001 iiot-temperature && useradd --uid 21001 --gid 21001 --no-create-home --no-log-init --shell /usr/sbin/nologin iiot-temperature && \
    groupadd -g 21002 iiot-level && useradd --uid 21002 --gid 21002 --no-create-home --no-log-init --shell /usr/sbin/nologin iiot-level && \
    groupadd -g 21003 iiot-heater && useradd --uid 21003 --gid 21003 --no-create-home --no-log-init --shell /usr/sbin/nologin iiot-heater && \
    groupadd -g 21004 iiot-valve && useradd --uid 21004 --gid 21004 --no-create-home --no-log-init --shell /usr/sbin/nologin iiot-valve && \
    groupadd -g 21005 iiot-camera && useradd --uid 21005 --gid 21005 --no-create-home --no-log-init --shell /usr/sbin/nologin iiot-camera && \
    groupadd -g 21006 iiot-environment && useradd --uid 21006 --gid 21006 --no-create-home --no-log-init --shell /usr/sbin/nologin iiot-environment && \
    groupadd -g 21007 iiot-energy && useradd --uid 21007 --gid 21007 --no-create-home --no-log-init --shell /usr/sbin/nologin iiot-energy && \
    groupadd -g 21008 iiot-plant && useradd --uid 21008 --gid 21008 --no-create-home --no-log-init --shell /usr/sbin/nologin iiot-plant && \
    groupadd -g 21009 iiot-process-controller && useradd --uid 21009 --gid 21009 --no-create-home --no-log-init --shell /usr/sbin/nologin iiot-process-controller && \
    groupadd -g 21010 iiot-management && useradd --uid 21010 --gid 21010 --no-create-home --no-log-init --shell /usr/sbin/nologin iiot-management
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py ./
COPY dashboard.html ./
