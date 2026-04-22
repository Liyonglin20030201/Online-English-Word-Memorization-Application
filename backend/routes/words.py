from flask import Blueprint, request, jsonify, make_response
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
import os
import csv
import io
from datetime import datetime
from models import Word
from extensions import db
from config import Config

words_bp = Blueprint('words', __name__)


def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS


@words_bp.route('', methods=['GET'])
@login_required
def get_words():
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        status = request.args.get('status', '')
        difficulty = request.args.get('difficulty', '')
        scene = request.args.get('scene', '')
        search = request.args.get('search', '')
        
        if not isinstance(page, int) or page < 1:
            page = 1
        if not isinstance(per_page, int) or per_page < 1 or per_page > 100:
            per_page = 20
        
        query = Word.query.filter_by(user_id=current_user.id)
        
        if status and status != 'all' and isinstance(status, str):
            query = query.filter_by(status=status)
        if difficulty and difficulty != 'all' and isinstance(difficulty, str):
            query = query.filter_by(difficulty=difficulty)
        if scene and scene != 'all' and isinstance(scene, str):
            query = query.filter_by(scene=scene)
        if search and isinstance(search, str) and len(search.strip()) > 0:
            search_term = f'%{search.strip()}%'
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
        
    except Exception as e:
        return jsonify({'error': f'获取单词列表失败: {str(e)}'}), 500


@words_bp.route('/<int:word_id>', methods=['GET'])
@login_required
def get_word(word_id):
    try:
        if not isinstance(word_id, int) or word_id < 1:
            return jsonify({'error': '无效的单词ID'}), 400
        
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
        
    except Exception as e:
        return jsonify({'error': f'获取单词失败: {str(e)}'}), 500


@words_bp.route('', methods=['POST'])
@login_required
def create_word():
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': '请求体不能为空'}), 400
        
        english = data.get('english', '').strip() if data.get('english') else ''
        chinese = data.get('chinese', '').strip() if data.get('chinese') else ''
        
        if not english or not chinese:
            return jsonify({'error': '英文单词和中文释义不能为空'}), 400
        
        if not isinstance(english, str) or len(english) < 1 or len(english) > 100:
            return jsonify({'error': '英文单词长度应在1-100个字符之间'}), 400
        
        if not isinstance(chinese, str) or len(chinese) < 1 or len(chinese) > 500:
            return jsonify({'error': '中文释义长度应在1-500个字符之间'}), 400
        
        existing = Word.query.filter_by(
            user_id=current_user.id,
            english=english
        ).first()
        
        if existing:
            return jsonify({'error': '该单词已存在'}), 400
        
        phonetic = data.get('phonetic', '').strip() if data.get('phonetic') else ''
        if phonetic and len(phonetic) > 100:
            return jsonify({'error': '音标长度不能超过100个字符'}), 400
        
        example = data.get('example', '').strip() if data.get('example') else ''
        
        difficulty = data.get('difficulty', 'medium')
        if difficulty not in ['easy', 'medium', 'hard']:
            difficulty = 'medium'
        
        scene = data.get('scene', 'general')
        if not isinstance(scene, str) or len(scene) > 50:
            scene = 'general'
        
        word = Word(
            user_id=current_user.id,
            english=english,
            phonetic=phonetic,
            chinese=chinese,
            example=example,
            difficulty=difficulty,
            scene=scene,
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
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'添加单词失败: {str(e)}'}), 500


@words_bp.route('/<int:word_id>', methods=['PUT'])
@login_required
def update_word(word_id):
    try:
        if not isinstance(word_id, int) or word_id < 1:
            return jsonify({'error': '无效的单词ID'}), 400
        
        word = Word.query.filter_by(id=word_id, user_id=current_user.id).first()
        
        if not word:
            return jsonify({'error': '单词不存在'}), 404
        
        data = request.get_json()
        
        if not data:
            return jsonify({'error': '请求体不能为空'}), 400
        
        if 'english' in data:
            english = data['english'].strip() if data.get('english') else ''
            if not english or len(english) > 100:
                return jsonify({'error': '英文单词长度应在1-100个字符之间'}), 400
            existing = Word.query.filter(
                Word.user_id == current_user.id,
                Word.english == english,
                Word.id != word_id
            ).first()
            if existing:
                return jsonify({'error': '该单词已存在'}), 400
            word.english = english
        
        if 'chinese' in data:
            chinese = data['chinese'].strip() if data.get('chinese') else ''
            if not chinese or len(chinese) > 500:
                return jsonify({'error': '中文释义长度应在1-500个字符之间'}), 400
            word.chinese = chinese
        
        if 'phonetic' in data:
            phonetic = data.get('phonetic', '').strip() if data.get('phonetic') else ''
            if len(phonetic) > 100:
                return jsonify({'error': '音标长度不能超过100个字符'}), 400
            word.phonetic = phonetic
        
        if 'example' in data:
            example = data.get('example', '').strip() if data.get('example') else ''
            word.example = example
        
        if 'difficulty' in data:
            difficulty = data['difficulty']
            if difficulty in ['easy', 'medium', 'hard']:
                word.difficulty = difficulty
        
        if 'scene' in data:
            scene = data.get('scene', 'general')
            if isinstance(scene, str) and len(scene) <= 50:
                word.scene = scene
        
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
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'更新单词失败: {str(e)}'}), 500


@words_bp.route('/<int:word_id>', methods=['DELETE'])
@login_required
def delete_word(word_id):
    try:
        if not isinstance(word_id, int) or word_id < 1:
            return jsonify({'error': '无效的单词ID'}), 400
        
        word = Word.query.filter_by(id=word_id, user_id=current_user.id).first()
        
        if not word:
            return jsonify({'error': '单词不存在'}), 404
        
        db.session.delete(word)
        db.session.commit()
        
        return jsonify({'message': '单词删除成功'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'删除单词失败: {str(e)}'}), 500


@words_bp.route('/import', methods=['POST'])
@login_required
def import_words():
    try:
        if 'file' not in request.files:
            return jsonify({'error': '没有上传文件'}), 400
        
        file = request.files['file']
        
        if not file or file.filename == '':
            return jsonify({'error': '没有选择文件'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': '只支持CSV文件'}), 400
        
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
                
                if len(english) > 100 or len(chinese) > 500:
                    skipped_count += 1
                    continue
                
                existing = Word.query.filter_by(
                    user_id=current_user.id,
                    english=english
                ).first()
                
                if existing:
                    skipped_count += 1
                    continue
                
                phonetic = row.get('phonetic', '').strip() if row.get('phonetic') else ''
                if len(phonetic) > 100:
                    phonetic = phonetic[:100]
                
                example = row.get('example', '').strip() if row.get('example') else ''
                
                difficulty = row.get('difficulty', 'medium')
                if difficulty not in ['easy', 'medium', 'hard']:
                    difficulty = 'medium'
                
                scene = row.get('scene', 'general')
                if len(scene) > 50:
                    scene = scene[:50]
                
                word = Word(
                    user_id=current_user.id,
                    english=english,
                    phonetic=phonetic,
                    chinese=chinese,
                    example=example,
                    difficulty=difficulty,
                    scene=scene,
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
        db.session.rollback()
        return jsonify({'error': f'文件解析失败: {str(e)}'}), 500


@words_bp.route('/export', methods=['GET'])
@login_required
def export_words():
    try:
        words = Word.query.filter_by(user_id=current_user.id).all()
        
        output = io.StringIO()
        writer = csv.writer(output)
        
        writer.writerow(['english', 'phonetic', 'chinese', 'example', 'difficulty', 'scene', 'status'])
        
        for word in words:
            writer.writerow([
                word.english or '',
                word.phonetic or '',
                word.chinese or '',
                word.example or '',
                word.difficulty or 'medium',
                word.scene or 'general',
                word.status or 'new'
            ])
        
        output.seek(0)
        
        response = make_response(output.getvalue())
        response.headers['Content-Disposition'] = 'attachment; filename=words.csv'
        response.headers['Content-type'] = 'text/csv; charset=utf-8'
        
        return response
        
    except Exception as e:
        return jsonify({'error': f'导出失败: {str(e)}'}), 500


@words_bp.route('/categories', methods=['GET'])
@login_required
def get_categories():
    try:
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
        
    except Exception as e:
        return jsonify({'error': f'获取分类失败: {str(e)}'}), 500
