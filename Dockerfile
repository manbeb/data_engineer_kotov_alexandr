# Используем Debian-based образ, где есть apt
FROM mysql:8.0-debian

# Устанавливаем Python3 и pip
RUN apt-get update && apt-get install -y \
    python3 \
    python3-pip \
    && rm -rf /var/lib/apt/lists/*

RUN pip3 install mysql-connector-python --break-system-packages

COPY schema.sql /docker-entrypoint-initdb.d/schema.sql

COPY src/generate_data.py /scripts/generate_data.py
COPY src/aggregate_metrics.py /scripts/aggregate_metrics.py

# Создаем папку для вывода
RUN mkdir -p /output

# Скрипт точки входа
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]
CMD ["mysqld"]
