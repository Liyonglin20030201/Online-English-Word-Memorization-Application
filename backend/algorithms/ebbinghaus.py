from datetime import datetime, timedelta
from typing import List, Optional


class EbbinghausAlgorithm:
    """
    艾宾浩斯遗忘曲线算法
    根据用户的记忆情况计算下次复习时间
    """
    
    INTERVALS = [
        5 / 1440,
        30 / 1440,
        12 / 24,
        1,
        2,
        4,
        7,
        15,
        30,
        60
    ]
    
    @staticmethod
    def calculate_next_review(
        review_count: int, 
        is_correct: bool, 
        current_time: Optional[datetime] = None,
        difficulty: str = 'medium'
    ) -> datetime:
        """
        根据复习次数、记忆结果和单词难度计算下次复习时间
        
        Args:
            review_count: 已复习次数
            is_correct: 当前记忆是否正确
            current_time: 当前时间，默认为现在
            difficulty: 单词难度 (easy, medium, hard)
            
        Returns:
            下次复习时间
        """
        if current_time is None:
            current_time = datetime.utcnow()
        
        if not is_correct:
            return current_time + timedelta(minutes=5)
        
        if review_count < len(EbbinghausAlgorithm.INTERVALS):
            interval_days = EbbinghausAlgorithm.INTERVALS[review_count]
        else:
            interval_days = EbbinghausAlgorithm.INTERVALS[-1] * 2
        
        multiplier = EbbinghausAlgorithm.get_difficulty_multiplier(difficulty)
        interval_days = interval_days * multiplier
        
        return current_time + timedelta(days=interval_days)
    
    @staticmethod
    def get_difficulty_multiplier(difficulty: str) -> float:
        """
        根据单词难度获取时间间隔乘数
        
        Args:
            difficulty: 难度等级 (easy, medium, hard)
            
        Returns:
            时间间隔乘数
        """
        multipliers = {
            'easy': 1.5,
            'medium': 1.0,
            'hard': 0.7
        }
        return multipliers.get(difficulty, 1.0)
    
    @staticmethod
    def get_word_status(review_count: int, correct_count: int, total_reviews: int) -> str:
        """
        根据复习情况判断单词状态
        
        Args:
            review_count: 已复习次数
            correct_count: 正确次数
            total_reviews: 总复习次数
            
        Returns:
            单词状态: new, learning, reviewing, mastered
        """
        if review_count == 0:
            return 'new'
        
        if review_count < 3:
            return 'learning'
        
        accuracy = correct_count / total_reviews if total_reviews > 0 else 0
        
        if accuracy >= 0.9 and review_count >= 5:
            return 'mastered'
        
        return 'reviewing'
    
    @staticmethod
    def is_due_for_review(next_review: Optional[datetime], current_time: Optional[datetime] = None) -> bool:
        """
        判断单词是否到期需要复习
        
        Args:
            next_review: 下次复习时间
            current_time: 当前时间
            
        Returns:
            是否需要复习
        """
        if next_review is None:
            return True
        
        if current_time is None:
            current_time = datetime.utcnow()
        
        return current_time >= next_review
