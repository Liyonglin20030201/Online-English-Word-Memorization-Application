from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
import os
import csv
import io
from datetime import datetime
from models import Word
from app import db
from config import Config

words_bp = Blueprint('words', __name__)


def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS


@words_bp.route('', methods=['GET'])
@login_required
def get_words():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    status = request.args.get('status')
    difficulty = request.args.get('difficulty')
    scene = request.args.get('scene')
    search = request.args.get('search')
    
    query = Word.query.filter_by(user_id=current_user.id)
    
    if status and status != 'all':
        query = query.filter_by(status=status)
    if difficulty and difficulty != 'all':
        query = query.filter_by(difficulty=difficulty)
    if scene and scene != 'all':
        query = query.filter_by(scene=scene)
    if search:
        search_term = f'%{search}%'
        query = query.filter(
            db.or_(
                Word.english.ilike(search_term),
                Word.chinese.ilike(search_term)
            )
        )
    
    pagination = query.order_by(Word.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    words = [{
        'id': w.id,
        'english': w.english,
        'phonetic': w.phonetic,
        'chinese': w.chinese,
        'example': w.example,
        'difficulty': w.difficulty,
        'scene': w.scene,
        'status': w.status,
        'review_count': w.review_count,
        'correct_count': w.correct_count,
        'next_review': w.next_review.isoformat() if w.next_review else None,
        'last_review': w.last_review.isoformat() if w.last_review else None,
        'created_at': w.created_at.isoformat()
    } for w in pagination.items]
    
    return jsonify({
        'words': words,
        'total': pagination.total,
        'pages': pagination.pages,
        'current_page': page
    }), 200


@words_bp.route('/<int:word_id>', methods=['GET'])
@login_required
def get_word(word_id):
    word = Word.query.filter_by(id=word_id, user_id=current_user.id).first()
    
    if not word:
        return jsonify({'error': '单词不存在'}), 404
    
    return jsonify({
        'word': {
            'id': word.id,
            'english': word.english,
            'phonetic': word.phonetic,
            'chinese': word.chinese,
            'example': word.example,
            'difficulty': word.difficulty,
            'scene': word.scene,
            'status': word.status,
            'review_count': word.review_count,
            'correct_count': word.correct_count,
            'next_review': word.next_review.isoformat() if word.next_review else None,
            'last_review': word.last_review.isoformat() if word.last_review else None,
            'created_at': word.created_at.isoformat()
        }
    }), 200


@words_bp.route('', methods=['POST'])
@login_required
def create_word():
    data = request.get_json()
    
    if not data or 'english' not in data or 'chinese' not in data:
        return jsonify({'error': '英文单词和中文释义不能为空'}), 400
    
    english = data['english'].strip()
    chinese = data['chinese'].strip()
    
    existing = Word.query.filter_by(
        user_id=current_user.id,
        english=english
    ).first()
    
    if existing:
        return jsonify({'error': '该单词已存在'}), 400
    
    word = Word(
        user_id=current_user.id,
        english=english,
        phonetic=data.get('phonetic', '').strip(),
        chinese=chinese,
        example=data.get('example', '').strip(),
        difficulty=data.get('difficulty', 'medium'),
        scene=data.get('scene', 'general'),
        status='new'
    )
    
    db.session.add(word)
    db.session.commit()
    
    return jsonify({
        'message': '单词添加成功',
        'word': {
            'id': word.id,
            'english': word.english,
            'phonetic': word.phonetic,
            'chinese': word.chinese,
            'example': word.example,
            'difficulty': word.difficulty,
            'scene': word.scene,
            'status': word.status
        }
    }), 201


@words_bp.route('/<int:word_id>', methods=['PUT'])
@login_required
def update_word(word_id):
    word = Word.query.filter_by(id=word_id, user_id=current_user.id).first()
    
    if not word:
        return jsonify({'error': '单词不存在'}), 404
    
    data = request.get_json()
    
    if 'english' in data:
        english = data['english'].strip()
        existing = Word.query.filter(
            Word.user_id == current_user.id,
            Word.english == english,
            Word.id != word_id
        ).first()
        if existing:
            return jsonify({'error': '该单词已存在'}), 400
        word.english = english
    
    if 'chinese' in data:
        word.chinese = data['chinese'].strip()
    if 'phonetic' in data:
        word.phonetic = data['phonetic'].strip()
    if 'example' in data:
        word.example = data['example'].strip()
    if 'difficulty' in data:
        word.difficulty = data['difficulty']
    if 'scene' in data:
        word.scene = data['scene']
    
    db.session.commit()
    
    return jsonify({
        'message': '单词更新成功',
        'word': {
            'id': word.id,
            'english': word.english,
            'phonetic': word.phonetic,
            'chinese': word.chinese,
            'example': word.example,
            'difficulty': word.difficulty,
            'scene': word.scene
        }
    }), 200


@words_bp.route('/<int:word_id>', methods=['DELETE'])
@login_required
def delete_word(word_id):
    word = Word.query.filter_by(id=word_id, user_id=current_user.id).first()
    
    if not word:
        return jsonify({'error': '单词不存在'}), 404
    
    db.session.delete(word)
    db.session.commit()
    
    return jsonify({'message': '单词删除成功'}), 200


@words_bp.route('/import', methods=['POST'])
@login_required
def import_words():
    if 'file' not in request.files:
        return jsonify({'error': '没有上传文件'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'error': '没有选择文件'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'error': '只支持CSV文件'}), 400
    
    try:
        stream = io.TextIOWrapper(file.stream, encoding='utf-8-sig')
        reader = csv.DictReader(stream)
        
        imported_count = 0
        skipped_count = 0
        errors = []
        
        for row_num, row in enumerate(reader, start=2):
            try:
                english = row.get('english', '').strip()
                chinese = row.get('chinese', '').strip()
                
                if not english or not chinese:
                    skipped_count += 1
                    continue
                
                existing = Word.query.filter_by(
                    user_id=current_user.id,
                    english=english
                ).first()
                
                if existing:
                    skipped_count += 1
                    continue
                
                word = Word(
                    user_id=current_user.id,
                    english=english,
                    phonetic=row.get('phonetic', '').strip(),
                    chinese=chinese,
                    example=row.get('example', '').strip(),
                    difficulty=row.get('difficulty', 'medium'),
                    scene=row.get('scene', 'general'),
                    status='new'
                )
                
                db.session.add(word)
                imported_count += 1
                
            except Exception as e:
                errors.append(f'第{row_num}行: {str(e)}')
                skipped_count += 1
        
        db.session.commit()
        
        return jsonify({
            'message': '导入完成',
            'imported': imported_count,
            'skipped': skipped_count,
            'errors': errors
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'文件解析失败: {str(e)}'}), 500


@words_bp.route('/export', methods=['GET'])
@login_required
def export_words():
    from flask import make_response
    
    words = Word.query.filter_by(user_id=current_user.id).all()
    
    output = io.StringIO()
    writer = csv.writer(output)
    
    writer.writerow(['english', 'phonetic', 'chinese', 'example', 'difficulty', 'scene', 'status'])
    
    for word in words:
        writer.writerow([
            word.english,
            word.phonetic or '',
            word.chinese,
            word.example or '',
            word.difficulty,
            word.scene,
            word.status
        ])
    
    output.seek(0)
    
    response = make_response(output.getvalue())
    response.headers['Content-Disposition'] = 'attachment; filename=words.csv'
    response.headers['Content-type'] = 'text/csv; charset=utf-8'
    
    return response


@words_bp.route('/categories', methods=['GET'])
@login_required
def get_categories():
    difficulties = db.session.query(Word.difficulty).filter_by(
        user_id=current_user.id
    ).distinct().all()
    
    scenes = db.session.query(Word.scene).filter_by(
        user_id=current_user.id
    ).distinct().all()
    
    statuses = db.session.query(Word.status).filter_by(
        user_id=current_user.id
    ).distinct().all()
    
    return jsonify({
        'difficulties': [d[0] for d in difficulties if d[0]],
        'scenes': [s[0] for s in scenes if s[0]],
        'statuses': [st[0] for st in statuses if st[0]]
    }), 200
