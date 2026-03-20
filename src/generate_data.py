import random
import datetime
import mysql.connector
from mysql.connector import errorcode

DB_CONFIG = {
    'user': 'root',
    'password': 'rootpassword',
    'host': '127.0.0.1',
    'port': '3306',
    'database': 'forum_db'
}

ACTION_TYPES = [
    'first_visit', 'registration', 'login', 'logout', 
    'create_topic', 'view_topic', 'delete_topic', 'write_post'
]

def get_connection():
    try:
        return mysql.connector.connect(**DB_CONFIG)
    except mysql.connector.Error as err:
        print(f"Ошибка подключения: {err}")
        exit(1)

def generate_dataset(days=30):
    conn = get_connection()
    cursor = conn.cursor()
    
    # Очистка данных
    cursor.execute("SET FOREIGN_KEY_CHECKS = 0;")
    cursor.execute("TRUNCATE TABLE action_logs;")
    cursor.execute("TRUNCATE TABLE posts;")
    cursor.execute("TRUNCATE TABLE topics;")
    cursor.execute("TRUNCATE TABLE users;")
    cursor.execute("SET FOREIGN_KEY_CHECKS = 1;")
    
    users_pool = []
    topics_pool = []
    
    start_date = datetime.datetime.now() - datetime.timedelta(days=days)
    logs_buffer = []
    
    print(f"Генерация данных за {days} дней...")

    for day_offset in range(days):
        current_date = start_date + datetime.timedelta(days=day_offset)
        
        def random_time(dt):
            return dt + datetime.timedelta(
                hours=random.randint(0, 23),
                minutes=random.randint(0, 59),
                seconds=random.randint(0, 59)
            )

        # 1. Базовая генерация (минимум 5 каждого типа + рандом)
        # Чтобы упростить логику гарантий, сначала сгенерируем обязательные минимумы, потом добьем рандомом
        
        daily_actions = {}
        for action in ACTION_TYPES:
            count = 5 + random.randint(0, 20)
            daily_actions[action] = count

        # Специфическая логика для создания тем (ошибки)
        # Требуется минимум 2 ошибки 'not_logged_in'
        # Мы добавим их отдельно, а в общем счетчике учтем успешные
        
        # Генерация событий
        for action, count in daily_actions.items():
            for i in range(count):
                ts = random_time(current_date)
                user_id = None
                target_id = None
                status = 'success'
                error_reason = None

                if action == 'registration':
                    username = f"user_{random.randint(1000, 9999)}_{day_offset}_{i}"
                    cursor.execute("INSERT INTO users (username) VALUES (%s);", (username,))
                    conn.commit()
                    new_id = cursor.lastrowid
                    users_pool.append(new_id)
                    user_id = new_id
                    target_id = new_id

                elif action == 'login':
                    if users_pool:
                        user_id = random.choice(users_pool)
                    else:
                        continue # Пропуск, если нет юзеров

                elif action == 'logout':
                    if users_pool:
                        user_id = random.choice(users_pool)
                    else:
                        continue

                elif action == 'first_visit':
                    if users_pool and random.random() > 0.3:
                        user_id = random.choice(users_pool)
                
                elif action == 'view_topic':
                    if topics_pool:
                        target_id = random.choice(topics_pool)
                        if users_pool and random.random() > 0.2:
                            user_id = random.choice(users_pool)
                
                elif action == 'delete_topic':
                    if topics_pool and users_pool:
                        target_id = random.choice(topics_pool)
                        user_id = random.choice(users_pool)

                elif action == 'write_post':
                    # 50/50 анонимы
                    is_anon = random.random() < 0.5
                    if not is_anon and users_pool:
                        user_id = random.choice(users_pool)
                    else:
                        user_id = None # Аноним
                    
                    if topics_pool:
                        target_id = random.choice(topics_pool)
                        # Создаем пост в БД
                        cursor.execute(
                            "INSERT INTO posts (topic_id, author_id, content, is_anonymous) VALUES (%s, %s, %s, %s);",
                            (target_id, user_id, "Post content", 1 if user_id is None else 0)
                        )
                        conn.commit()
                        target_id = cursor.lastrowid # В логе храним ID поста
                    else:
                        continue # Нет тем, некуда писать

                elif action == 'create_topic':
                    if users_pool:
                        user_id = random.choice(users_pool)
                        cursor.execute(
                            "INSERT INTO topics (title, author_id) VALUES (%s, %s);",
                            (f"Topic day {day_offset} #{i}", user_id)
                        )
                        conn.commit()
                        tid = cursor.lastrowid
                        topics_pool.append(tid)
                        target_id = tid
                    else:
                        continue

                logs_buffer.append((user_id, action, target_id, status, error_reason, ts))

        # --- Гарантированные условия ---
        
        # 1. Минимум 2 ошибки создания темы (не залогинен)
        for _ in range(2):
            ts = random_time(current_date)
            logs_buffer.append((None, 'create_topic', None, 'error', 'not_logged_in', ts))

        # 2. Добиваем баланс постов, если нужно (в цикле выше уже рандом 50/50, но можно форсировать)
        # Для простоты оставим как есть, рандом на большой выборке даст ~50%

    # Массовая вставка логов
    if logs_buffer:
        insert_query = """
        INSERT INTO action_logs (user_id, action_type, target_id, status, error_reason, occurred_at)
        VALUES (%s, %s, %s, %s, %s, %s)
        """
        cursor.executemany(insert_query, logs_buffer)
        conn.commit()
    
    cursor.close()
    conn.close()
    print("Датасет успешно сгенерирован и загружен в MySQL.")

if __name__ == "__main__":
    generate_dataset(days=30)
