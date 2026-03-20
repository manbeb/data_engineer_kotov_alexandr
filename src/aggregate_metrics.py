import argparse
import csv
import mysql.connector
from datetime import datetime

DB_CONFIG = {
    'user': 'root',
    'password': 'rootpassword',
    'host': '127.0.0.1',
    'port': '3306',
    'database': 'forum_db'
}

def parse_date(date_str):
    formats = ["%Y-%m-%d", "%d.%m.%Y", "%Y/%m/%d"]
    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue
    raise ValueError(f"Неверный формат даты: {date_str}")

def aggregate_data(start_date_str, end_date_str):
    start_date = parse_date(start_date_str)
    end_date = parse_date(end_date_str)
    
    conn = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor()

    # Запрос для MySQL 8.0+
    query = """
    WITH daily_stats AS (
        SELECT 
            DATE(occurred_at) as day,
            COUNT(CASE WHEN action_type = 'registration' AND status = 'success' THEN 1 END) as new_accounts,
            COUNT(CASE WHEN action_type = 'write_post' THEN 1 END) as total_posts,
            COUNT(CASE WHEN action_type = 'write_post' AND user_id IS NULL THEN 1 END) as anon_posts,
            COUNT(CASE WHEN action_type = 'create_topic' AND status = 'success' THEN 1 END) as new_topics_success
        FROM action_logs
        WHERE occurred_at >= %s AND occurred_at < DATE_ADD(%s, INTERVAL 1 DAY)
        GROUP BY DATE(occurred_at)
    ),
    cumulative_topics AS (
        SELECT 
            day,
            SUM(new_topics_success) OVER (ORDER BY day) as total_topics_cumulative
        FROM daily_stats
    ),
    joined_data AS (
        SELECT 
            ds.day,
            ds.new_accounts,
            ds.total_posts,
            CASE 
                WHEN ds.total_posts > 0 THEN ROUND((ds.anon_posts / ds.total_posts) * 100, 2)
                ELSE 0.00
            END as anon_posts_percent,
            ct.total_topics_cumulative,
            LAG(ct.total_topics_cumulative) OVER (ORDER BY ds.day) as prev_total_topics
        FROM daily_stats ds
        JOIN cumulative_topics ct ON ds.day = ct.day
    )
    SELECT 
        day,
        new_accounts,
        anon_posts_percent,
        total_posts,
        CASE 
            WHEN prev_total_topics IS NULL OR prev_total_topics = 0 THEN NULL
            ELSE ROUND(((total_topics_cumulative - prev_total_topics) / prev_total_topics) * 100, 2)
        END as topics_growth_percent
    FROM joined_data
    ORDER BY day;
    """

    cursor.execute(query, (start_date, end_date))
    rows = cursor.fetchall()
    
    output_file = 'output/aggregated_report.csv'
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['day', 'new_accounts', 'anon_posts_percent', 'total_posts', 'topics_growth_percent'])
        writer.writerows(rows)
    
    print(f"Отчет сохранен в {output_file}")
    cursor.close()
    conn.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Агрегация метрик форума (MySQL)")
    parser.add_argument("--start", required=True, help="Дата начала (YYYY-MM-DD)")
    parser.add_argument("--end", required=True, help="Дата конца (YYYY-MM-DD)")
    
    args = parser.parse_args()
    
    try:
        aggregate_data(args.start, args.end)
    except Exception as e:
        print(f"Ошибка выполнения: {e}")
