# -*- coding: utf-8 -*-
"""MVP: Оценка проектных рисков на основе качества документов"""

import os
import json
import re
import math
from collections import Counter

# ============================================================================
# ТИПЫ ДОКУМЕНТОВ И ИХ ВЕСОВЫЕ КОЭФФИЦИЕНТЫ
# ============================================================================

DOCUMENT_TYPES = {
    "tz": {"name": "ТЗ (Техническое задание)", "weight_system": 0.9, "weight_mgmt": 0.7},
    "zni": {"name": "ЗНИ (Заключение)", "weight_system": 0.6, "weight_mgmt": 0.8},
    "kp": {"name": " КП (Коммерческое предложение)", "weight_system": 0.5, "weight_mgmt": 0.6},
    "instr": {"name": "Инструкция", "weight_system": 0.4, "weight_mgmt": 0.5},
    "prikaz": {"name": "Приказ", "weight_system": 0.3, "weight_mgmt": 0.9},
    "sz": {"name": "СЗ (Служебная записка)", "weight_system": 0.4, "weight_mgmt": 0.7},
    "ustav": {"name": "Устав проекта", "weight_system": 0.8, "weight_mgmt": 0.9},
    "plan_risk": {"name": "План управления рисками", "weight_system": 0.9, "weight_mgmt": 0.9},
    "interim_report": {"name": "Промежуточные отчёты", "weight_system": 0.6, "weight_mgmt": 0.7},
    "final_report": {"name": "Отчёт по проекту", "weight_system": 0.7, "weight_mgmt": 0.8},
    "plan": {"name": "Пром План проекта", "weight_system": 0.7, "weight_mgmt": 0.8},
}

# Ключевые слова для оценки качества по типам документов
QUALITY_KEYWORDS = {
    "tz": ["цель", "требование", "функционал", "производительность", "безопасность", "интерфейс", "модуль", "система"],
    "zni": ["заключение", "рекомендация", "анализ", "оценка", "риски", "предложение", "вывод"],
    "kp": ["стоимость", "срок", "условия", "предложение", "цена", "оплата", "договор"],
    "instr": ["порядок", "действие", "правило", "инструкция", "алгоритм", "шаг", "последовательность"],
    "prikaz": ["приказываю", "обязать", "разработать", "утвердить", "назначить", "контроль"],
    "sz": ["докладываю", "прошу", "предлагаю", "рассмотреть", "связан", "проблема"],
    "ustav": ["цель проекта", "задачи", "стейкхолдер", "диапазон", "критерий", "руководитель"],
    "plan_risk": ["вероятность", "влияние", "ответственный", "мероприятие", "контрмера", "мониторинг"],
    "interim_report": ["этап", "прогресс", "статус", "отклонение", "план", "факт"],
    "final_report": ["результат", "итог", "завершение", "достигнут", "рекомендация", "вывод"],
    "plan": ["расписание", "ресурс", "бюджет", "этап", "задача", "ответственный", "срок"],
}

# Текстовые паттерны для оценки полноты
COMPLETENESS_PATTERNS = [
    r'\d{1,3}[.,]\d{1,2}%\s*(?:цель|задача|план|прогресс)',  # проценты
    r'стр\.\s*\d+',  # ссылки на страницы
    r'раздел\s+[IVX\d]+',  # разделы
    r'пункт\s+\d+',  # пункты
    r'таблица\s+\d+',  # таблицы
    r'рис\.\s*\d+',  # рисунки
]


class DocumentQualityModel:
    """Локальная ML-модель для оценки качества документов"""
    
    def __init__(self):
        self.quality_keywords = QUALITY_KEYWORDS
        self.completeness_patterns = COMPLETENESS_PATTERNS
    
    def extract_text_from_content(self, content):
        """Извлечение текста из содержимого (для MVP - просто используем content)"""
        return content.strip() if content else ""
    
    def calculate_keyword_score(self, text, doc_type):
        """Оценка по ключевым словам"""
        if not text:
            return 0.0
        
        text_lower = text.lower()
        keywords = self.quality_keywords.get(doc_type, [])
        
        if not keywords:
            return 0.0
        
        found_keywords = [kw for kw in keywords if kw in text_lower]
        keyword_score = len(found_keywords) / len(keywords)
        
        return min(keyword_score, 1.0)
    
    def calculate_completeness_score(self, text):
        """Оценка полноты документа"""
        if not text:
            return 0.0
        
        text_lower = text.lower()
        matched_patterns = sum(1 for pattern in self.completeness_patterns 
                             if re.search(pattern, text_lower))
        
        # Максимум 6 паттернов для полной оценки
        completeness_score = min(matched_patterns / 6.0, 1.0)
        
        return completeness_score
    
    def calculate_length_score(self, text):
        """Оценка достаточности длины текста"""
        if not text:
            return 0.0
        
        words = text.split()
        word_count = len(words)
        
        # Оптимально 500-5000 слов
        if word_count < 100:
            return word_count / 100.0 * 0.3
        elif word_count < 500:
            return 0.3 + (word_count - 100) / 400.0 * 0.4
        elif word_count <= 5000:
            return 0.7 + (word_count - 500) / 4500.0 * 0.3
        else:
            return 1.0
    
    def calculate_quality_score(self, content, doc_type):
        """Расчёт итоговой оценки качества документа (0.0 - 1.0)"""
        text = self.extract_text_from_content(content)
        
        if not text or len(text.strip()) < 10:
            return 0.01
        
        # Веса компонентов оценки
        keyword_weight = 0.4
        completeness_weight = 0.3
        length_weight = 0.3
        
        keyword_score = self.calculate_keyword_score(text, doc_type)
        completeness_score = self.calculate_completeness_score(text)
        length_score = self.calculate_length_score(text)
        
        # Итоговая оценка
        quality_score = (keyword_score * keyword_weight + 
                        completeness_score * completeness_weight + 
                        length_score * length_weight)
        
        # Нормализация в диапазон [0.01, 1.0]
        quality_score = max(0.01, min(quality_score, 1.0))
        
        return round(quality_score, 2)


# ============================================================================
# МОДЕЛЬ ДАННЫХ
# ============================================================================

class Project:
    def __init__(self, name, priority):
        self.name = name
        self.priority = priority  # Приоритет проекта (целое число от 1 до 10)
        self.documents = []
        self.results = None
    
    def add_document(self, doc_type, content):
        doc = {
            "type": doc_type,
            "content": content,
            "quality_score": None
        }
        self.documents.append(doc)
        return doc
    
    def calculate_risk(self, model):
        """Расчёт рисков на основе оценок документов"""
        if not self.documents:
            return None
        
        # Преобразование приоритета (1-10) в влияние риска (0.01-1.0)
        impact = max(0.01, min((self.priority / 10.0), 1.0))
        
        model_results = []
        total_system_risk = 0.0
        total_mgmt_risk = 0.0
        doc_count = 0
        
        for doc in self.documents:
            quality_score = model.calculate_quality_score(
                doc["content"], doc["type"]
            )
            doc["quality_score"] = quality_score
            
            doc_type_info = DOCUMENT_TYPES.get(doc["type"], {})
            weight_system = doc_type_info.get("weight_system", 0.5)
            weight_mgmt = doc_type_info.get("weight_mgmt", 0.5)
            
            # Вес риска = вероятность * влияние * вес типа
            # Вероятность = 1 - quality_score (чем хуже документ, тем выше вероятность риска)
            probability = round(1.0 - quality_score, 2)
            
            system_risk = round(probability * impact * weight_system, 2)
            mgmt_risk = round(probability * impact * weight_mgmt, 2)
            
            total_system_risk += system_risk
            total_mgmt_risk += mgmt_risk
            doc_count += 1
            
            model_results.append({
                "doc_type": doc["type"],
                "quality_score": quality_score,
                "probability": probability,
                "system_risk": system_risk,
                "mgmt_risk": mgmt_risk,
            })
        
        # Средние значения
        avg_system_risk = round(total_system_risk / doc_count, 2) if doc_count > 0 else 0
        avg_mgmt_risk = round(total_mgmt_risk / doc_count, 2) if doc_count > 0 else 0
        avg_risk = round((avg_system_risk + avg_mgmt_risk) / 2, 2)
        
        # Нормализация итогового риска в диапазон [0.01, 0.99]
        final_risk = max(0.01, min(avg_risk, 0.99))
        
        self.results = {
            "documents": model_results,
            "avg_system_risk": avg_system_risk,
            "avg_mgmt_risk": avg_mgmt_risk,
            "final_risk": round(final_risk, 2),
        }
        
        return self.results


# ============================================================================
# ХРАНИЛИЩЕ ДАННЫХ (JSON-файл)
# ============================================================================

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'projects_data.json')

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            # Инициализация структуры данных
            if "users" not in data:
                data["users"] = []
            for project in data.get("projects", []):
                if "permissions" not in project:
                    project["permissions"] = {
                        "visible": False,
                        "editable": False,
                        "user_permissions": {},
                        "project_users": []
                    }
                if "user_permissions" not in project["permissions"]:
                    project["permissions"]["user_permissions"] = {}
                if "project_users" not in project["permissions"]:
                    project["permissions"]["project_users"] = []
            return data
    return {"projects": [], "users": []}

def save_data(data):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ============================================================================
# ИНИЦИАЛИЗАЦИЯ
# ============================================================================

model = DocumentQualityModel()
data = load_data()
