import os
from flask import Flask, render_template, request, session, redirect, url_for
from flask_socketio import SocketIO, emit
from werkzeug.utils import secure_filename
from tinydb import TinyDB

app = Flask(__name__)
app.config['SECRET_KEY'] = 'ngocdat_super_pro'
app.config['UPLOAD_FOLDER'] = 'static'
socketio = SocketIO(app)

# Khởi tạo Database lưu tin nhắn
db = TinyDB('db.json')
msg_table = db.table('messages')

IMAGE_EXT = ('.png', '.jpg', '.jpeg', '.gif', '.webp')
VIDEO_EXT = ('.mp4', '.webm', '.ogg')

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        user = request.form.get('username')
        if user:
            session['username'] = user
            return redirect(url_for('chat'))
    return render_template('login.html', login_bg=session.get('login_bg', ''))

@app.route('/chat')
def chat():
    if 'username' not in session: return redirect(url_for('index'))
    # Lấy lịch sử tin nhắn từ database
    history = msg_table.all()
    return render_template('index.html', 
                           username=session['username'], 
                           chat_bg=session.get('chat_bg', ''),
                           history=history)

@app.route('/upload_file', methods=['POST'])
def upload_file():
    file = request.files.get('file')
    if file and file.filename:
        filename = secure_filename(file.filename)
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        file_url = url_for('static', filename=filename)
        file_type = 'image' if filename.lower().endswith(IMAGE_EXT) else 'video' if filename.lower().endswith(VIDEO_EXT) else 'other'
        
        data = {'user': session['username'], 'msg': '', 'file_url': file_url, 'file_type': file_type}
        msg_table.insert(data) # Lưu vào database
        socketio.emit('announce_message', data)
    return '', 204

@app.route('/change_bg', methods=['POST'])
def change_bg():
    bg_type = request.form.get('bg_type')
    file = request.files.get('bg_file')
    if file:
        filename = secure_filename(file.filename)
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        session[f'{bg_type}_bg'] = url_for('static', filename=filename)
    return redirect(url_for('index' if bg_type == 'login' else 'chat'))

@app.route('/logout')
def logout():
    session.pop('username', None)
    return redirect(url_for('index'))

@socketio.on('message')
def handle_message(data):
    msg_table.insert(data) # Lưu tin nhắn văn bản
    emit('announce_message', data, broadcast=True)

if __name__ == '__main__':
    if not os.path.exists('static'): os.makedirs('static')
    socketio.run(app, debug=True, host='0.0.0.0', port=5000)