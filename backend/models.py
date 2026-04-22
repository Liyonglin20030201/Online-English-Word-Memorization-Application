from datetime import datetime
from flask_login import UserMixin
from extensions import db


class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=True)
    daily_goal = db.Column(db.Integer, default=20)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    words = db.relationship('Word', backref='user', lazy=True, cascade='all, delete-orphan')
    study_records = db.relationship('StudyRecord', backref='user', lazy=True, cascade='all, delete-orphan')
    daily_streaks = db.relationship('DailyStreak', backref='user', lazy=True, cascade='all, delete-orphan')

    def __repr__(self):
        return f'<User {self.username}>'


class Word(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    english = db.Column(db.String(100), nullable=False)
    phonetic = db.Column(db.String(100), nullable=True)
    chinese = db.Column(db.String(500), nullable=False)
    example = db.Column(db.Text, nullable=True)
    difficulty = db.Column(db.String(20), default='medium')
    scene = db.Column(db.String(50), default='general')
    status = db.Column(db.String(20), default='new')
    review_count = db.Column(db.Integer, default=0)
    correct_count = db.Column(db.Integer, default=0)
    next_review = db.Column(db.DateTime, nullable=True)
    last_review = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f'<Word {self.english}>'


class StudyRecord(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    word_id = db.Column(db.Integer, db.ForeignKey('word.id'), nullable=False)
    is_correct = db.Column(db.Boolean, nullable=False)
    study_date = db.Column(db.Date, nullable=False)
    study_time = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<StudyRecord user_id={self.user_id} word_id={self.word_id}>'


class DailyStreak(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    study_date = db.Column(db.Date, unique=True, nullable=False)
    words_studied = db.Column(db.Integer, default=0)
    study_duration = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<DailyStreak user_id={self.user_id} date={self.study_date}>'
