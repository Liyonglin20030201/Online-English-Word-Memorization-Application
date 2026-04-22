from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from datetime import datetime, date, timedelta
from models import Word, StudyRecord, DailyStreak
from extensions import db
from algorithms.ebbinghaus import EbbinghausAlgorithm

study_bp = Blueprint('study', __name__)


@study_bp.route('/today', methods=['GET'])
@login_required
def get_today_words():
    try:
        mode = request.args.get('mode', 'learn')
        count = request.args.get('count', current_user.daily_goal, type=int)
        
        if mode not in ['learn', 'review']:
            mode = 'learn'
        
        if not isinstance(count, int) or count < 1 or count > 200:
            count = current_user.daily_goal
        
        today = date.today()
        now = datetime.utcnow()
        
        if mode == 'review':
            words = Word.query.filter(
                Word.user_id == current_user.id,
                Word.status != 'new',
                Word.next_review <= now
            ).order_by(Word.next_review.asc()).limit(count).all()
        else:
            new_words = Word.query.filter_by(
                user_id=current_user.id,
                status='new'
            ).order_by(Word.created_at.asc()).limit(count).all()
            
            review_words = Word.query.filter(
                Word.user_id == current_user.id,
                Word.status != 'new',
                Word.next_review <= now
            ).order_by(Word.next_review.asc()).limit(count // 2).all()
            
            words = new_words + review_words
        
        result = [{
            'id': w.id,
            'english': w.english,
            'phonetic': w.phonetic,
            'chinese': w.chinese,
            'example': w.example,
            'difficulty': w.difficulty,
            'scene': w.scene,
            'status': w.status,
            'review_count': w.review_count,
            'is_new': w.status == 'new'
        } for w in words]
        
        return jsonify({
            'words': result,
            'mode': mode,
            'count': len(result)
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'获取今日单词失败: {str(e)}'}), 500


@study_bp.route('/review', methods=['POST'])
@login_required
def record_review():
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': '请求体不能为空'}), 400
        
        if 'word_id' not in data or 'is_correct' not in data:
            return jsonify({'error': '缺少必要参数'}), 400
        
        word_id = data['word_id']
        is_correct = data['is_correct']
        study_time = data.get('study_time', 0)
        
        if not isinstance(word_id, int) or word_id < 1:
            return jsonify({'error': '无效的单词ID'}), 400
        
        if not isinstance(is_correct, bool):
            return jsonify({'error': 'is_correct 必须是布尔值'}), 400
        
        if not isinstance(study_time, int) or study_time < 0:
            study_time = 0
        
        word = Word.query.filter_by(id=word_id, user_id=current_user.id).first()
        
        if not word:
            return jsonify({'error': '单词不存在'}), 404
        
        now = datetime.utcnow()
        today = date.today()
        
        word.review_count += 1
        if is_correct:
            word.correct_count += 1
        word.last_review = now
        
        next_review = EbbinghausAlgorithm.calculate_next_review(
            word.review_count - 1,
            is_correct,
            now,
            word.difficulty
        )
        word.next_review = next_review
        
        word.status = EbbinghausAlgorithm.get_word_status(
            word.review_count,
            word.correct_count,
            word.review_count
        )
        
        study_record = StudyRecord(
            user_id=current_user.id,
            word_id=word.id,
            is_correct=is_correct,
            study_date=today,
            study_time=study_time
        )
        db.session.add(study_record)
        
        daily_streak = DailyStreak.query.filter_by(
            user_id=current_user.id,
            study_date=today
        ).first()
        
        if not daily_streak:
            daily_streak = DailyStreak(
                user_id=current_user.id,
                study_date=today,
                words_studied=1,
                study_duration=study_time
            )
            db.session.add(daily_streak)
        else:
            daily_streak.words_studied += 1
            daily_streak.study_duration += study_time
        
        db.session.commit()
        
        return jsonify({
            'message': '复习记录已保存',
            'word': {
                'id': word.id,
                'status': word.status,
                'review_count': word.review_count,
                'correct_count': word.correct_count,
                'next_review': word.next_review.isoformat() if word.next_review else None
            }
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'保存复习记录失败: {str(e)}'}), 500


@study_bp.route('/progress', methods=['GET'])
@login_required
def get_daily_progress():
    try:
        today = date.today()
        
        daily_streak = DailyStreak.query.filter_by(
            user_id=current_user.id,
            study_date=today
        ).first()
        
        words_today = daily_streak.words_studied if daily_streak else 0
        study_time_today = daily_streak.study_duration if daily_streak else 0
        
        now = datetime.utcnow()
        review_due = Word.query.filter(
            Word.user_id == current_user.id,
            Word.status != 'new',
            Word.next_review <= now
        ).count()
        
        new_words = Word.query.filter_by(
            user_id=current_user.id,
            status='new'
        ).count()
        
        return jsonify({
            'daily_goal': current_user.daily_goal,
            'words_today': words_today,
            'study_time_today': study_time_today,
            'progress': min(words_today / current_user.daily_goal * 100, 100) if current_user.daily_goal > 0 else 0,
            'review_due': review_due,
            'new_words_available': new_words
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'获取每日进度失败: {str(e)}'}), 500


@study_bp.route('/counts', methods=['GET'])
@login_required
def get_word_counts():
    try:
        total = Word.query.filter_by(user_id=current_user.id).count()
        
        new_count = Word.query.filter_by(
            user_id=current_user.id,
            status='new'
        ).count()
        
        learning_count = Word.query.filter_by(
            user_id=current_user.id,
            status='learning'
        ).count()
        
        reviewing_count = Word.query.filter_by(
            user_id=current_user.id,
            status='reviewing'
        ).count()
        
        mastered_count = Word.query.filter_by(
            user_id=current_user.id,
            status='mastered'
        ).count()
        
        now = datetime.utcnow()
        due_count = Word.query.filter(
            Word.user_id == current_user.id,
            Word.status != 'new',
            Word.next_review <= now
        ).count()
        
        return jsonify({
            'total': total,
            'new': new_count,
            'learning': learning_count,
            'reviewing': reviewing_count,
            'mastered': mastered_count,
            'due_for_review': due_count
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'获取单词统计失败: {str(e)}'}), 500
