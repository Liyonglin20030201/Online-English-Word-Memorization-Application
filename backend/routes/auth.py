from flask import Blueprint, request, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from models import User
from app import db

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    
    if not data or 'username' not in data or 'password' not in data:
        return jsonify({'error': '用户名和密码不能为空'}), 400
    
    username = data['username'].strip()
    password = data['password']
    email = data.get('email', '').strip()
    
    if len(username) < 2 or len(username) > 20:
        return jsonify({'error': '用户名长度应在2-20个字符之间'}), 400
    
    if len(password) < 6:
        return jsonify({'error': '密码长度至少6个字符'}), 400
    
    if User.query.filter_by(username=username).first():
        return jsonify({'error': '用户名已存在'}), 400
    
    if email and User.query.filter_by(email=email).first():
        return jsonify({'error': '邮箱已被注册'}), 400
    
    user = User(
        username=username,
        password_hash=generate_password_hash(password),
        email=email if email else None
    )
    
    db.session.add(user)
    db.session.commit()
    
    return jsonify({
        'message': '注册成功',
        'user': {
            'id': user.id,
            'username': user.username,
            'email': user.email
        }
    }), 201


@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    
    if not data or 'username' not in data or 'password' not in data:
        return jsonify({'error': '用户名和密码不能为空'}), 400
    
    username = data['username'].strip()
    password = data['password']
    
    user = User.query.filter_by(username=username).first()
    
    if not user or not check_password_hash(user.password_hash, password):
        return jsonify({'error': '用户名或密码错误'}), 401
    
    login_user(user)
    
    return jsonify({
        'message': '登录成功',
        'user': {
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'daily_goal': user.daily_goal
        }
    }), 200


@auth_bp.route('/logout', methods=['POST'])
@login_required
def logout():
    logout_user()
    return jsonify({'message': '已退出登录'}), 200


@auth_bp.route('/me', methods=['GET'])
@login_required
def get_current_user():
    return jsonify({
        'user': {
            'id': current_user.id,
            'username': current_user.username,
            'email': current_user.email,
            'daily_goal': current_user.daily_goal
        }
    }), 200


@auth_bp.route('/update', methods=['PUT'])
@login_required
def update_user():
    data = request.get_json()
    
    if 'daily_goal' in data:
        daily_goal = data['daily_goal']
        if isinstance(daily_goal, int) and daily_goal > 0 and daily_goal <= 500:
            current_user.daily_goal = daily_goal
    
    if 'email' in data:
        email = data['email'].strip()
        if email:
            existing = User.query.filter_by(email=email).first()
            if existing and existing.id != current_user.id:
                return jsonify({'error': '邮箱已被使用'}), 400
            current_user.email = email
    
    if 'password' in data:
        password = data['password']
        if len(password) >= 6:
            current_user.password_hash = generate_password_hash(password)
    
    db.session.commit()
    
    return jsonify({
        'message': '更新成功',
        'user': {
            'id': current_user.id,
            'username': current_user.username,
            'email': current_user.email,
            'daily_goal': current_user.daily_goal
        }
    }), 200
