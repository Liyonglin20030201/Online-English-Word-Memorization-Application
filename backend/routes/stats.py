from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from datetime import datetime, date, timedelta
from sqlalchemy import func, and_
from models import Word, StudyRecord, DailyStreak
from extensions import db

stats_bp = Blueprint('stats', __name__)


@stats_bp.route('/overview', methods=['GET'])
@login_required
def get_overview():
    try:
        total_words = Word.query.filter_by(user_id=current_user.id).count()
        
        mastered = Word.query.filter_by(
            user_id=current_user.id,
            status='mastered'
        ).count()
        
        today = date.today()
        week_ago = today - timedelta(days=7)
        
        week_study = DailyStreak.query.filter(
            DailyStreak.user_id == current_user.id,
            DailyStreak.study_date >= week_ago
        ).all()
        
        week_words = sum(s.words_studied for s in week_study)
        week_time = sum(s.study_duration for s in week_study)
        
        streak = calculate_streak(current_user.id, today)
        
        return jsonify({
            'total_words': total_words,
            'mastered_words': mastered,
            'week_words': week_words,
            'week_time': week_time,
            'current_streak': streak
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'获取概览失败: {str(e)}'}), 500


def calculate_streak(user_id, today):
    try:
        current_date = today
        streak = 0
        
        while True:
            daily = DailyStreak.query.filter_by(
                user_id=user_id,
                study_date=current_date
            ).first()
            
            if daily and daily.words_studied > 0:
                streak += 1
                current_date -= timedelta(days=1)
            else:
                break
        
        return streak
    except Exception:
        return 0


@stats_bp.route('/word-distribution', methods=['GET'])
@login_required
def get_word_distribution():
    try:
        status_counts = db.session.query(
            Word.status,
            func.count(Word.id)
        ).filter_by(
            user_id=current_user.id
        ).group_by(Word.status).all()
        
        difficulty_counts = db.session.query(
            Word.difficulty,
            func.count(Word.id)
        ).filter_by(
            user_id=current_user.id
        ).group_by(Word.difficulty).all()
        
        scene_counts = db.session.query(
            Word.scene,
            func.count(Word.id)
        ).filter_by(
            user_id=current_user.id
        ).group_by(Word.scene).all()
        
        return jsonify({
            'by_status': {s: c for s, c in status_counts if s},
            'by_difficulty': {d: c for d, c in difficulty_counts if d},
            'by_scene': {s: c for s, c in scene_counts if s}
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'获取单词分布失败: {str(e)}'}), 500


@stats_bp.route('/daily-activity/<int:days>', methods=['GET'])
@login_required
def get_daily_activity(days):
    try:
        if not isinstance(days, int) or days < 1 or days > 365:
            days = 30
        
        today = date.today()
        start_date = today - timedelta(days=days - 1)
        
        daily_records = DailyStreak.query.filter(
            DailyStreak.user_id == current_user.id,
            DailyStreak.study_date >= start_date
        ).order_by(DailyStreak.study_date).all()
        
        records_dict = {
            r.study_date: {'words': r.words_studied, 'time': r.study_duration}
            for r in daily_records
        }
        
        result = []
        current_date = start_date
        
        while current_date <= today:
            record = records_dict.get(current_date, {'words': 0, 'time': 0})
            result.append({
                'date': current_date.isoformat(),
                'words_studied': record['words'],
                'study_time': record['time'],
                'active': record['words'] > 0
            })
            current_date += timedelta(days=1)
        
        return jsonify({
            'daily_activity': result,
            'days': days
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'获取每日活动失败: {str(e)}'}), 500


@stats_bp.route('/study-accuracy', methods=['GET'])
@login_required
def get_study_accuracy():
    try:
        total_records = StudyRecord.query.filter_by(
            user_id=current_user.id
        ).count()
        
        correct_records = StudyRecord.query.filter_by(
            user_id=current_user.id,
            is_correct=True
        ).count()
        
        accuracy = (correct_records / total_records * 100) if total_records > 0 else 0
        
        today = date.today()
        week_ago = today - timedelta(days=7)
        
        week_records = StudyRecord.query.filter(
            StudyRecord.user_id == current_user.id,
            StudyRecord.study_date >= week_ago
        ).all()
        
        week_total = len(week_records)
        week_correct = sum(1 for r in week_records if r.is_correct)
        week_accuracy = (week_correct / week_total * 100) if week_total > 0 else 0
        
        return jsonify({
            'total_accuracy': round(accuracy, 2),
            'week_accuracy': round(week_accuracy, 2),
            'total_reviews': total_records,
            'correct_reviews': correct_records
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'获取学习准确率失败: {str(e)}'}), 500


@stats_bp.route('/difficulty-stats', methods=['GET'])
@login_required
def get_difficulty_stats():
    try:
        difficulties = ['easy', 'medium', 'hard']
        result = {}
        
        for diff in difficulties:
            words = Word.query.filter_by(
                user_id=current_user.id,
                difficulty=diff
            ).all()
            
            total = len(words)
            mastered = sum(1 for w in words if w.status == 'mastered')
            avg_reviews = sum(w.review_count for w in words) / total if total > 0 else 0
            
            result[diff] = {
                'total': total,
                'mastered': mastered,
                'mastery_rate': (mastered / total * 100) if total > 0 else 0,
                'avg_reviews': round(avg_reviews, 2)
            }
        
        return jsonify(result), 200
        
    except Exception as e:
        return jsonify({'error': f'获取难度统计失败: {str(e)}'}), 500
