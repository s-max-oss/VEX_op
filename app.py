import http.server
import socketserver
import json
import sqlite3
import hashlib
import datetime
from urllib.parse import urlparse, parse_qs

PORT = 8000

# 初始化数据库
def init_db():
    conn = sqlite3.connect('checkin.db')
    c = conn.cursor()
    
    # 不需要删除旧表，保留数据
    # c.execute('DROP TABLE IF EXISTS checkins')
    # c.execute('DROP TABLE IF EXISTS tasks')
    
    # 创建用户表
    c.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        is_admin INTEGER DEFAULT 0
    )''')
    
    # 创建任务表
    c.execute('''
    CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    # 创建打卡记录表
    c.execute('''
    CREATE TABLE IF NOT EXISTS checkins (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        task_id INTEGER NOT NULL,
        date TEXT NOT NULL,
        time INTEGER NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users (id),
        FOREIGN KEY (task_id) REFERENCES tasks (id),
        UNIQUE (user_id, task_id, date)
    )''')
    
    # 创建默认管理员用户
    c.execute('SELECT * FROM users WHERE username = ?', ('admin',))
    if not c.fetchone():
        admin_password = hashlib.sha256('admin123'.encode()).hexdigest()
        c.execute('INSERT INTO users (username, password, is_admin) VALUES (?, ?, ?)', ('admin', admin_password, 1))
    
    conn.commit()
    conn.close()

# 哈希密码
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# 数据库操作
def get_db():
    # 添加超时参数，防止数据库锁定
    conn = sqlite3.connect('checkin.db', timeout=10.0)
    conn.row_factory = sqlite3.Row
    return conn

class RequestHandler(http.server.SimpleHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
    
    def do_GET(self):
        parsed_url = urlparse(self.path)
        path = parsed_url.path
        query = parse_qs(parsed_url.query)
        
        # API routes
        if path == '/api/users':
            self.handle_get_users()
        elif path == '/api/tasks':
            self.handle_get_tasks()
        elif path == '/api/checkins':
            self.handle_get_checkins(query)
        elif path == '/api/leaderboard':
            self.handle_get_leaderboard(query)
        else:
            # 静态文件服务
            super().do_GET()
    
    def do_POST(self):
        parsed_url = urlparse(self.path)
        path = parsed_url.path
        
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)
        data = json.loads(post_data)
        
        if path == '/api/login':
            self.handle_login(data)
        elif path == '/api/register':
            self.handle_register(data)
        elif path == '/api/tasks':
            self.handle_create_task(data)
        elif path == '/api/checkins':
            self.handle_create_checkin(data)
        elif path == '/api/tasks/edit':
            self.handle_edit_task(data)
        elif path == '/api/tasks/delete':
            self.handle_delete_task(data)
        elif path == '/api/users/delete':
            self.handle_delete_user(data)
    
    def send_json(self, data, status=200):
        self.send_response(status)
        self.send_header('Content-type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())
    
    def handle_login(self, data):
        username = data.get('username')
        password = data.get('password')
        
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute('SELECT * FROM users WHERE username = ?', (username,))
            user = c.fetchone()
            conn.close()
            
            if user and user['password'] == hash_password(password):
                self.send_json({
                    'success': True,
                    'user': {
                        'id': user['id'],
                        'username': user['username'],
                        'is_admin': user['is_admin']
                    }
                })
            else:
                self.send_json({'success': False, 'message': '用户名或密码错误'}, 401)
        except Exception as e:
            print(f"Error in handle_login: {e}")
            self.send_json({'success': False, 'message': f'登录失败: {str(e)}'}, 500)
    
    def handle_register(self, data):
        username = data.get('username')
        password = data.get('password')
        
        try:
            conn = get_db()
            c = conn.cursor()
            
            # 检查用户名是否已存在
            c.execute('SELECT * FROM users WHERE username = ?', (username,))
            if c.fetchone():
                conn.close()
                self.send_json({'success': False, 'message': '用户名已存在'}, 400)
                return
            
            # 创建新用户
            hashed_password = hash_password(password)
            c.execute('INSERT INTO users (username, password) VALUES (?, ?)', (username, hashed_password))
            conn.commit()
            
            # 获取新用户信息
            c.execute('SELECT * FROM users WHERE username = ?', (username,))
            user = c.fetchone()
            conn.close()
            
            self.send_json({
                'success': True,
                'user': {
                    'id': user['id'],
                    'username': user['username'],
                    'is_admin': user['is_admin']
                }
            })
        except Exception as e:
            print(f"Error in handle_register: {e}")
            self.send_json({'success': False, 'message': f'注册失败: {str(e)}'}, 500)
    
    def handle_get_users(self):
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute('SELECT id, username, is_admin FROM users')
            users = [dict(row) for row in c.fetchall()]
            conn.close()
            self.send_json(users)
        except Exception as e:
            print(f"Error in handle_get_users: {e}")
            self.send_json([], 500)
    
    def handle_delete_user(self, data):
        user_id = data.get('id')
        
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute('DELETE FROM users WHERE id = ?', (user_id,))
            conn.commit()
            conn.close()
            
            self.send_json({'success': True})
        except Exception as e:
            print(f"Error in handle_delete_user: {e}")
            self.send_json({'success': False, 'message': f'删除用户失败: {str(e)}'}, 500)
    
    def handle_get_tasks(self):
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute('SELECT * FROM tasks ORDER BY created_at DESC')
            tasks = [dict(row) for row in c.fetchall()]
            conn.close()
            self.send_json(tasks)
        except Exception as e:
            print(f"Error in handle_get_tasks: {e}")
            self.send_json([], 500)
    
    def handle_create_task(self, data):
        name = data.get('name')
        
        if not name or name.strip() == '':
            self.send_json({'success': False, 'message': '任务名称不能为空'}, 400)
            return
        
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute('INSERT INTO tasks (name) VALUES (?)', (name,))
            conn.commit()
            
            # 获取新任务信息
            c.execute('SELECT * FROM tasks WHERE id = ?', (c.lastrowid,))
            task = dict(c.fetchone())
            conn.close()
            
            self.send_json({'success': True, 'task': task})
        except Exception as e:
            print(f"Error in handle_create_task: {e}")
            self.send_json({'success': False, 'message': f'添加任务失败: {str(e)}'}, 500)
    
    def handle_edit_task(self, data):
        task_id = data.get('id')
        name = data.get('name')
        
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute('UPDATE tasks SET name = ? WHERE id = ?', (name, task_id))
            conn.commit()
            conn.close()
            
            self.send_json({'success': True})
        except Exception as e:
            print(f"Error in handle_edit_task: {e}")
            self.send_json({'success': False, 'message': f'编辑任务失败: {str(e)}'}, 500)
    
    def handle_delete_task(self, data):
        task_id = data.get('id')
        
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute('DELETE FROM tasks WHERE id = ?', (task_id,))
            conn.commit()
            conn.close()
            
            self.send_json({'success': True})
        except Exception as e:
            print(f"Error in handle_delete_task: {e}")
            self.send_json({'success': False, 'message': f'删除任务失败: {str(e)}'}, 500)
    
    def handle_get_checkins(self, query):
        try:
            user_id = query.get('user_id', [None])[0]
            task_id = query.get('task_id', [None])[0]
            date = query.get('date', [None])[0]
            
            conn = get_db()
            c = conn.cursor()
            
            sql = 'SELECT c.*, u.username, t.name as task_name FROM checkins c '
            sql += 'JOIN users u ON c.user_id = u.id '
            sql += 'JOIN tasks t ON c.task_id = t.id '
            
            conditions = []
            params = []
            
            if user_id:
                conditions.append('c.user_id = ?')
                params.append(user_id)
            if task_id:
                conditions.append('c.task_id = ?')
                params.append(task_id)
            if date:
                conditions.append('c.date = ?')
                params.append(date)
            
            if conditions:
                sql += 'WHERE ' + ' AND '.join(conditions)
            
            c.execute(sql, params)
            checkins = [dict(row) for row in c.fetchall()]
            conn.close()
            
            self.send_json(checkins)
        except Exception as e:
            print(f"Error in handle_get_checkins: {e}")
            self.send_json([], 500)
    
    def handle_create_checkin(self, data):
        user_id = data.get('user_id')
        task_id = data.get('task_id')
        date = data.get('date', datetime.date.today().isoformat())
        time = data.get('time')
        
        try:
            conn = get_db()
            c = conn.cursor()
            
            try:
                c.execute('''
                    INSERT OR REPLACE INTO checkins (user_id, task_id, date, time)
                    VALUES (?, ?, ?, ?)
                ''', (user_id, task_id, date, time))
                conn.commit()
                conn.close()
                self.send_json({'success': True})
            except sqlite3.IntegrityError:
                conn.close()
                self.send_json({'success': False, 'message': '打卡记录已存在'}, 400)
        except Exception as e:
            print(f"Error in handle_create_checkin: {e}")
            self.send_json({'success': False, 'message': f'打卡失败: {str(e)}'}, 500)
    
    def handle_get_leaderboard(self, query):
        try:
            task_id = query.get('task_id', [None])[0]
            type = query.get('type', ['day'])[0]  # 默认日排行
            
            conn = get_db()
            c = conn.cursor()
            
            # 计算日期范围
            import datetime
            today = datetime.date.today()
            if type == 'day':
                # 日排行：只查询今天的数据
                start_date = today.isoformat()
                date_condition = f"c.date = '{start_date}'"
            elif type == 'week':
                # 周排行：查询过去7天的数据
                start_date = (today - datetime.timedelta(days=6)).isoformat()
                end_date = today.isoformat()
                date_condition = f"c.date BETWEEN '{start_date}' AND '{end_date}'"
            else:
                # 默认查询所有数据
                date_condition = "1=1"
            
            if task_id:
                # 按任务获取排行榜，时间越短排名越高
                c.execute(f'''
                    SELECT u.id, u.username, c.time, c.date
                    FROM users u
                    JOIN checkins c ON u.id = c.user_id
                    WHERE c.task_id = ? AND u.is_admin = 0 AND {date_condition}
                    GROUP BY u.id
                    ORDER BY c.time ASC
                ''', (task_id,))
            else:
                # 获取所有任务的排行榜
                c.execute(f'''
                    SELECT t.id as task_id, t.name as task_name, u.id as user_id, u.username, MIN(c.time) as best_time, c.date
                    FROM tasks t
                    LEFT JOIN checkins c ON t.id = c.task_id AND {date_condition}
                    LEFT JOIN users u ON c.user_id = u.id AND u.is_admin = 0
                    GROUP BY t.id, u.id
                    HAVING u.id IS NOT NULL
                    ORDER BY t.id, best_time ASC
                ''')
            
            leaderboard = [dict(row) for row in c.fetchall()]
            conn.close()
            
            self.send_json(leaderboard)
        except Exception as e:
            print(f"Error in handle_get_leaderboard: {e}")
            self.send_json([], 500)

if __name__ == '__main__':
    init_db()
    # 使用0.0.0.0绑定所有网络接口
    with socketserver.TCPServer(('0.0.0.0', PORT), RequestHandler) as httpd:
        print(f'Server running at http://0.0.0.0:{PORT}')
        print(f'Local access: http://localhost:{PORT}')
        httpd.serve_forever()
