#!/bin/bash
set -e

echo ">>> Starting MySQL server..."

# Запускаем MySQL сервер в фоновом режиме
# --user=mysql важно, так как в контейнере процесс должен идти от имени пользователя mysql
mysqld --user=mysql &
MYSQL_PID=$!

# Ждем, пока MySQL станет доступен
echo ">>> Waiting for MySQL to be ready..."
until mysql -u root -prootpassword -h 127.0.0.1 -P 3306 -e "SELECT 1" > /dev/null 2>&1; do
    echo "  - Still waiting..."
    sleep 2
done

echo ">>> MySQL is ready! Starting data generation..."

# Запускаем генерацию данных
python3 /scripts/generate_data.py

echo ">>> Data generation complete!"

# Оставляем процесс MySQL в foreground, чтобы контейнер не завершался
# Это важно: если главный процесс завершится, контейнер остановится
wait $MYSQL_PID
