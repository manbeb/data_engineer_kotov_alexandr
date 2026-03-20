## Быстрый старт

```bash
# Сборка и запуск (всё внутри контейнера)
docker compose up -d

# Просмотр логов (генерация запустится автоматически)
docker logs -f forum_mysql_db

# Запуск агрегации (подставьте нужные даты)
docker exec -it forum_mysql_db python3 /scripts/aggregate_metrics.py --start 2026-02-20 --end 2026-03-20

# Копирование результата на хост
docker cp forum_mysql_db:/output/aggregated_report.csv ./output/
