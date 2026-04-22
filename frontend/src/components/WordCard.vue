<template>
  <div 
    class="word-card-wrapper"
    :class="{ flipped: isFlipped }"
    @click="handleClick"
  >
    <div class="word-card">
      <div class="card-face card-front">
        <div class="card-content">
          <div class="word-english">{{ word.english }}</div>
          <div v-if="word.phonetic" class="word-phonetic">
            {{ word.phonetic }}
            <button 
              v-if="showSpeaker" 
              class="speaker-btn" 
              @click.stop="playAudio"
              type="button"
            >
              🔊
            </button>
          </div>
          <div class="card-hint">点击查看释义</div>
        </div>
        <div class="card-difficulty" :class="word.difficulty">
          {{ getDifficultyLabel(word.difficulty) }}
        </div>
      </div>
      
      <div class="card-face card-back">
        <div class="card-content">
          <div class="word-english">{{ word.english }}</div>
          <div class="word-chinese">{{ word.chinese }}</div>
          <div v-if="word.example" class="word-example">
            <span class="example-label">例句：</span>
            {{ word.example }}
          </div>
        </div>
        <div class="card-status" :class="word.status">
          {{ getStatusLabel(word.status) }}
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'

const props = defineProps({
  word: {
    type: Object,
    required: true
  },
  showSpeaker: {
    type: Boolean,
    default: true
  }
})

const emit = defineEmits(['speak'])

const isFlipped = ref(false)

const handleClick = () => {
  isFlipped.value = !isFlipped.value
}

const playAudio = () => {
  emit('speak', props.word.english)
}

const getDifficultyLabel = (difficulty) => {
  const labels = {
    easy: '简单',
    medium: '中等',
    hard: '困难'
  }
  return labels[difficulty] || '中等'
}

const getStatusLabel = (status) => {
  const labels = {
    new: '新单词',
    learning: '学习中',
    reviewing: '复习中',
    mastered: '已掌握'
  }
  return labels[status] || '新单词'
}

defineExpose({
  flip: () => { isFlipped.value = !isFlipped.value },
  reset: () => { isFlipped.value = false }
})
</script>

<style scoped>
.word-card-wrapper {
  perspective: 1000px;
  width: 100%;
  max-width: 400px;
  height: 300px;
  margin: 0 auto;
  cursor: pointer;
}

.word-card {
  position: relative;
  width: 100%;
  height: 100%;
  transform-style: preserve-3d;
  transition: transform var(--transition-normal);
}

.word-card-wrapper.flipped .word-card {
  transform: rotateY(180deg);
}

.card-face {
  position: absolute;
  width: 100%;
  height: 100%;
  backface-visibility: hidden;
  border-radius: var(--radius-lg);
  background-color: var(--bg-white);
  box-shadow: var(--shadow-lg);
  display: flex;
  flex-direction: column;
  padding: 24px;
}

.card-back {
  transform: rotateY(180deg);
}

.card-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  text-align: center;
}

.word-english {
  font-size: 36px;
  font-weight: 700;
  color: var(--text-color);
  margin-bottom: 12px;
}

.word-phonetic {
  font-size: 18px;
  color: var(--text-secondary);
  margin-bottom: 8px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.speaker-btn {
  background: none;
  border: none;
  font-size: 20px;
  cursor: pointer;
  padding: 0;
  transition: transform var(--transition-fast);
}

.speaker-btn:hover {
  transform: scale(1.2);
}

.word-chinese {
  font-size: 24px;
  color: var(--primary-color);
  font-weight: 600;
  margin-bottom: 16px;
}

.word-example {
  font-size: 14px;
  color: var(--text-secondary);
  line-height: 1.6;
  font-style: italic;
}

.example-label {
  font-style: normal;
  color: var(--text-light);
}

.card-hint {
  font-size: 14px;
  color: var(--text-light);
  margin-top: 20px;
}

.card-difficulty,
.card-status {
  position: absolute;
  top: 16px;
  right: 16px;
  padding: 4px 12px;
  border-radius: 20px;
  font-size: 12px;
  font-weight: 500;
}

.card-difficulty.easy {
  background-color: #e6f7e6;
  color: var(--success-color);
}

.card-difficulty.medium {
  background-color: #fff7e6;
  color: var(--warning-color);
}

.card-difficulty.hard {
  background-color: #fff0f0;
  color: var(--danger-color);
}

.card-status.new {
  background-color: #e6f4ff;
  color: var(--primary-color);
}

.card-status.learning {
  background-color: #fff7e6;
  color: var(--warning-color);
}

.card-status.reviewing {
  background-color: #f6ffed;
  color: var(--success-color);
}

.card-status.mastered {
  background-color: #f0f0f0;
  color: var(--text-secondary);
}

@media (max-width: 768px) {
  .word-card-wrapper {
    height: 260px;
  }
  
  .word-english {
    font-size: 28px;
  }
  
  .word-chinese {
    font-size: 20px;
  }
}
</style>
