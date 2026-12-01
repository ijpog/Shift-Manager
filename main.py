# -*- coding: utf-8 -*-
"""Сервис классификации РИД с ML-моделью"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import os
import json

# Путь к файлу обратной связи
FEEDBACK_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'feedback.json')

# ML-библиотеки (опционально)
try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.naive_bayes import MultinomialNB
    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False
import re

# ============================================================================
# БАЗА ЗНАНИЙ - расширенная с синонимами и фразами
# ============================================================================

TRAINING_DATA = [
    # Патент на изобретение
    ("patent_invention", "техническое решение устройство способ получения композиция вещество"),
    ("patent_invention", "изобретательский уровень промышленная применимость новизна полезный эффект"),
    ("patent_invention", "способ обработки материал структура элемент механизм механизм передачи"),
    ("patent_invention", "устройство содержит состоит из включает в себя характерный признак"),
    ("patent_invention", "технический результат достижение улучшение параметр характеристика"),
    ("patent_invention", "прибор apparatus apparatus device apparatus apparatus apparatus apparatus"),
    ("patent_invention", "способ выполнения метод обработка воздействие воздействие воздействие"),
    ("patent_invention", "формула изобретения consists of characterized by comprising"),
    ("patent_invention", "краткое описание чертежей фигур реферат формула полезная модель"),
    ("patent_invention", "предмет изобретения техническое решение решение задачи достижение эффекта"),
    
    # Полезная модель
    ("patent_utility_model", "полезная модель устройство конструкция деталь"),
    ("patent_utility_model", "формы контуры габариты пространственное расположение"),
    ("patent_utility_model", "полезная модель не требует изобретательского уровня"),
    ("patent_utility_model", "устройство состоит из корпус деталь соединение"),
    ("patent_utility_model", "полезная модель чертежи эскиз схема устройство"),
    ("patent_utility_model", "полезная модель пятилетний срок действие продление"),
    ("patent_utility_model", "устройство содержит корпус соединенный элемент"),
    ("patent_utility_model", "полезная модель регистрация ФИПС патент"),
    ("patent_utility_model", "полезная модель новизна промышленная применимость"),
    ("patent_utility_model", "устройство крепеж соединение деталь узел"),
    
    # Промышленный образец
    ("patent_industrial_design", "промышленный образец дизайн внешний вид"),
    ("patent_industrial_design", "эстетические особенности конфигурация орнамент цвет"),
    ("patent_industrial_design", "промышленный образец линии контур текстура поверхность"),
    ("patent_industrial_design", "дизайн изделия форма упаковка упаковка упаковка"),
    ("patent_industrial_design", "промышленный образец регистрация Роспатент чертежи"),
    ("patent_industrial_design", "внешний вид изделия оформление дизайн декор"),
    ("patent_industrial_design", "промышленный образец оригинальность новизна"),
    ("patent_industrial_design", "дизайн интерфейс интерфейс интерфейс интерфейс"),
    ("patent_industrial_design", "промышленный образец пятилетний срок продление двадцать пять"),
    ("patent_industrial_design", "внешнее оформление товар упаковка упаковка"),
    
    # Программа для ЭВМ
    ("copyright_software", "программа для ЭВМ компьютерная программа"),
    ("copyright_software", "исходный код объектный код алгоритм функция"),
    ("copyright_software", "база данных структура данных информация"),
    ("copyright_software", "программное обеспечение приложение мобильное приложение"),
    ("copyright_software", "интерфейс пользователя GUI интерфейс API"),
    ("copyright_software", "программа регистрация Роспатент ФИПС депонирование"),
    ("copyright_software", "код программа модуль класс объект"),
    ("copyright_software", "программа для ЭВМ реферат регистрация авторское право"),
    ("copyright_software", "компьютерная программа компьютерная программа компьютерная программа"),
    ("copyright_software", "программный код программный код программный код"),
    
    # Товарный знак
    ("trademark", "товарный знак знак обслуживания"),
    ("trademark", "бренд торговая марка фирменное наименование"),
    ("trademark", "логотип обозначение слоган слоган"),
    ("trademark", "товарный знак регистрация МКТУ класс"),
    ("trademark", "знак обслуживания услуга услуга услуга"),
    ("trademark", "товарный знак бренд бренд бренд бренд"),
    ("trademark", "товарный знак отличительный признак индивидуализация"),
    ("trademark", "товарный знак десятилетний срок продление"),
    ("trademark", "товарный знак регистрация Роспатент ФИПС"),
    ("trademark", "знак обслуживания обозначение услуга"),
    
    # Коммерческая тайна
    ("trade_secret", "коммерческая тайна ноу-хау секрет производства"),
    ("trade_secret", "конфиденциальная информация режим коммерческой тайны"),
    ("trade_secret", "несанкционированный доступ распространение информация"),
    ("trade_secret", "коммерческая тайна гриф конфиденциально секретно"),
    ("trade_secret", "положение о коммерческой тайной перечень сведений"),
    ("trade_secret", "коммерческая тайна бессрочная охрана конфиденциальность"),
    ("trade_secret", "ноу-хау техническая информация производственная информация"),
    ("trade_secret", "коммерческая тайна ФЗ-98 ГК РФ"),
    ("trade_secret", "коммерческая тайна трудовой договор договор НДЛ"),
    ("trade_secret", "секрет производства know-how ноу-хау"),
]

TYPE_INFO = {
    "patent_invention": {
        "name": "Патент на изобретение",
        "desc": "Техническое решение продукта или способа",
        "actions": [
            "Подать заявку в Роспатент (ФИПС)",
            "Подготовить описание, формулу, реферат, чертежи",
            "Провести патентный поиск для проверки новизны",
            "Рассмотреть PCT-заявку для международной защиты"
        ],
        "legal": "ГК РФ ч.4, ст.1350-1363",
        "timeline": "12-24 месяца",
        "cost": "От 16 000 руб.",
        "warning": "Не публикуйте решение до подачи заявки!"
    },
    "patent_utility_model": {
        "name": "Патент на полезную модель",
        "desc": "Устройство, менее строгие требования чем у изобретения",
        "actions": [
            "Подать заявку в Роспатент (ФИПС)",
            "Подготовить описание и чертежи устройства",
            "Провести патентный поиск",
            "Рассмотреть параллельную заявку на изобретение"
        ],
        "legal": "ГК РФ ч.4, ст.1352",
        "timeline": "6-12 месяцев",
        "cost": "От 3 500 руб.",
        "warning": "Только для устройств! Не для способов."
    },
    "patent_industrial_design": {
        "name": "Патент на промышленный образец",
        "desc": "Художественно-конструкторское решение внешнего вида",
        "actions": [
            "Подать заявку в Роспатент (ФИПС)",
            "Подготовить чертежи и фотографии изделия",
            "Провести патентный поиск",
            "Рассмотреть Гаагскую систему для международной защиты"
        ],
        "legal": "ГК РФ ч.4, ст.1348-1351",
        "timeline": "6-12 месяцев",
        "cost": "От 3 500 руб.",
        "warning": "Охраняется внешний вид, а не функция!"
    },
    "copyright_software": {
        "name": "Программа для ЭВМ (авторское право)",
        "desc": "Компьютерная программа, база данных",
        "actions": [
            "Зарегистрировать в Роспатенте (ФИПС)",
            "Зафиксировать дату создания (депонирование, нотариус)",
            "Подготовить текст программы и документацию",
            "Составить лицензионное соглашение"
        ],
        "legal": "ГК РФ ч.4, ст.1261-1270",
        "timeline": "2 месяца",
        "cost": "От 5 000 руб.",
        "warning": "Авторское право возникает при создании!"
    },
    "trademark": {
        "name": "Товарный знак",
        "desc": "Обозначение для индивидуализации товаров",
        "actions": [
            "Провести поиск по базам Роспатента на уникальность",
            "Подать заявку в Роспатент (ФИПС)",
            "Определить классы МКТУ",
            "Подготовить изображение знака"
        ],
        "legal": "ГК РФ ч.4, ст.1483-1512",
        "timeline": "12-18 месяцев",
        "cost": "От 17 000 руб. за 1 класс",
        "warning": "Не начинайте использование до регистрации!"
    },
    "trade_secret": {
        "name": "Коммерческая тайна (НОУ-Хау)",
        "desc": "Конфиденциальная информация с режимом защиты",
        "actions": [
            "Разработать положение о коммерческой тайне",
            "Ввести гриф на документы",
            "Составить перечень конфиденциальных сведений",
            "Обеспечить режим доступа, включить в трудовые договоры"
        ],
        "legal": "ГК РФ ч.4, ст.1465-1472, ФЗ-98",
        "timeline": "1-2 недели",
        "cost": "Расходы на документы",
        "warning": "Бессрочно, но при утечке сложно доказать!"
    }
}


# ============================================================================
# ML-МОДЕЛЬ НАИВНЫЙ БАЙЕСОВСКИЙ КЛАССИФИКАТОР
# ============================================================================

class RIDClassifierML:
    """ML-классификатор РИД на основе TF-IDF + Naive Bayes"""
    
    def __init__(self):
        self.vectorizer = None
        self.model = None
        self.classes = list(TYPE_INFO.keys())
        self._trained = False
        self._check_ml()
    
    def _check_ml(self):
        """Проверяем доступность sklearn"""
        self._has_ml = HAS_SKLEARN
    
    def train(self):
        """Обучение модели на обучающих данных"""
        if not self._has_ml:
            return False
        
        # Формируем тексты и метки
        texts = [item[1] for item in TRAINING_DATA]
        labels = [item[0] for item in TRAINING_DATA]
        
        # Добавляем обратную связь от экспертов
        feedback = self._load_feedback()
        for fb in feedback:
            if fb['correct']:
                texts.append(fb['text'])
                labels.append(fb['correct_type'])
            else:
                texts.append(fb['text'])
                labels.append(fb['wrong_type'])
        
        # TF-IDF векторизация
        self.vectorizer = TfidfVectorizer(
            lowercase=True,
            ngram_range=(1, 2)
        )
        
        # Преобразуем текст в матрицу
        X = self.vectorizer.fit_transform(texts)
        y = labels
        
        # Обучаем Naive Bayes
        self.model = MultinomialNB(alpha=0.1)
        self.model.fit(X, y)
        self._trained = True
        return True
    
    def _load_feedback(self):
        """Загрузка обратной связи из файла"""
        if os.path.exists(FEEDBACK_FILE):
            with open(FEEDBACK_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        return []
    
    def _save_feedback(self, feedback):
        """Сохранение обратной связи в файл"""
        with open(FEEDBACK_FILE, 'w', encoding='utf-8') as f:
            json.dump(feedback, f, ensure_ascii=False, indent=2)
    
    def add_feedback(self, text, wrong_type, correct_type, is_correct):
        """Добавление обратной связи и переобучение модели"""
        feedback = self._load_feedback()
        feedback.append({
            'text': text,
            'wrong_type': wrong_type,
            'correct_type': correct_type,
            'correct': is_correct
        })
        self._save_feedback(feedback)
        
        # Переобучаем модель
        if self._has_ml:
            self.train()
            return True
        return False
    
    def predict(self, text):
        """Предсказание типов РИД с ключевыми словами"""
        if not self._trained:
            return []
        
        # Векторизуем текст
        X = self.vectorizer.transform([text])
        
        # Получаем вероятности для каждого класса
        proba = self.model.predict_proba(X)[0]
        
        # Собираем ключевые слова для каждого типа
        type_keywords = {}
        for type_id in self.classes:
            keywords = [item[1].split() for item in TRAINING_DATA if item[0] == type_id]
            keywords = set(sum(keywords, []))
            type_keywords[type_id] = keywords
        
        # Ищем ключевые слова в тексте
        lower_text = text.lower()
        word_positions = {}
        for word in self.vectorizer.get_feature_names_out():
            if word.lower() in lower_text:
                word_positions[word.lower()] = lower_text.find(word.lower())
        
        results = []
        for cls, prob in zip(self.classes, proba):
            if prob > 0.01:  # Минимальный порог
                info = TYPE_INFO[cls]
                keywords = type_keywords[cls]
                
                # Находим ключевые слова в тексте
                found_keywords = []
                for kw in keywords:
                    if kw.lower() in lower_text:
                        found_keywords.append(kw)
                
                # Сортируем по позиции в тексте
                found_keywords.sort(key=lambda k: word_positions.get(k.lower(), 9999))
                
                results.append({
                    'type': cls,
                    'name': info['name'],
                    'desc': info['desc'],
                    'keywords': found_keywords[:10],  # Топ-10 ключевых слов
                    'match_count': len(found_keywords)
                })
        
        # Сортируем по количеству найденных ключевых слов
        results.sort(key=lambda x: x['match_count'], reverse=True)
        return results
    
    def fallback_classify(self, text):
        """Fallback: простой поиск по ключевым словам"""
        results = []
        lower_text = text.lower()
        
        for type_id, info in TYPE_INFO.items():
            # Собираем все ключевые слова из training data для этого типа
            keywords = [item[1].split() for item in TRAINING_DATA if item[0] == type_id]
            keywords = set(sum(keywords, []))
            
            # Находим ключевые слова в тексте
            found_keywords = []
            for kw in keywords:
                if kw.lower() in lower_text:
                    found_keywords.append(kw)
            
            if found_keywords:
                results.append({
                    'type': type_id,
                    'name': info['name'],
                    'desc': info['desc'],
                    'keywords': found_keywords[:10],
                    'match_count': len(found_keywords)
                })
        
        results.sort(key=lambda x: x['match_count'], reverse=True)
        return results


# ============================================================================
# ИЗВЛЕЧЕНИЕ ТЕКСТА
# ============================================================================

def extract_text(filepath):
    ext = os.path.splitext(filepath)[1].lower()
    if ext == '.docx':
        from docx import Document
        doc = Document(filepath)
        return '\n'.join(p.text for p in doc.paragraphs)
    elif ext == '.pdf':
        from PyPDF2 import PdfReader
        reader = PdfReader(filepath)
        return '\n'.join(p.extract_text() or '' for p in reader.pages)
    else:
        raise ValueError('Поддерживаются только .docx и .pdf')

# ============================================================================
# ГЕНЕРАЦИЯ ОТЧЁТА
# ============================================================================

def generate_report(results):
    lines = []
    lines.append('=' * 70)
    lines.append('ОТЧЁТ ПО КЛАССИФИКАЦИИ РИД')
    lines.append('=' * 70)
    lines.append('')
    
    for i, r in enumerate(results, 1):
        lines.append(f'{i}. {r["name"]}')
        lines.append(f'   Найдено ключевых слов: {r["match_count"]}')
        lines.append(f'   Описание: {r["desc"]}')
        
        info = TYPE_INFO[r['type']]
        lines.append('   Ключевые слова:')
        if r.get('keywords'):
            for kw in r['keywords']:
                lines.append(f'   • {kw}')
        else:
            lines.append('   —')
        
        lines.append('   Действия:')
        for a in info['actions']:
            lines.append(f'   - {a}')
        lines.append(f'   Нормативная база: {info["legal"]}')
        lines.append(f'   Сроки: {info["timeline"]}')
        lines.append(f'   Стоимость: {info["cost"]}')
        lines.append(f'   Внимание: {info["warning"]}')
        lines.append('')
    
    lines.append('-' * 70)
    lines.append('ПРЕДУПРЕЖДЕНИЕ: Отчёт носит рекомендательный характер.')
    lines.append('Не заменяет консультацию юриста.')
    lines.append('=' * 70)
    return '\n'.join(lines)

# ============================================================================
# GUI
# ============================================================================

class App:
    def __init__(self, root):
        self.root = root
        self.root.title('Классификатор РИД с ML')
        self.root.geometry('900x700')
        self.file_path = None
        self.current_results = []
        self.current_text = ""
        
        # Инициализация ML-модели
        self.classifier = RIDClassifierML()
        status = self.classifier.train()
        
        ttk.Label(root, text='Автоматическая классификация РИД', font=('Arial', 14, 'bold')).pack(pady=10)
        status_text = 'ML-модель активна' if status else 'Режим поиска по ключевым словам'
        ttk.Label(root, text=status_text, foreground='green' if status else 'orange').pack()
        ttk.Label(root, text='Загрузите описание РИД для определения типов и рекомендаций').pack()
        
        frame = ttk.Frame(root)
        frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        ttk.Label(frame, text='Файл не выбран').pack(anchor='w', pady=5)
        ttk.Button(frame, text='Выбрать файл (.docx, .pdf)', command=self.browse).pack(anchor='w', pady=5)
        ttk.Button(frame, text='Классифицировать', command=self.classify).pack(anchor='w', pady=5)
        
        self.text = scrolledtext.ScrolledText(frame, wrap='word', font=('Arial', 10))
        self.text.pack(fill='both', expand=True, pady=10)
        
        # Кнопки обратной связи (скрыты по умолчанию)
        self.feedback_frame = ttk.Frame(frame)
        self.feedback_btn_da = ttk.Button(self.feedback_frame, text='ДА — верно', command=lambda: self.feedback(True), state='disabled')
        self.feedback_btn_da.pack(side='left', padx=5)
        self.feedback_btn_net = ttk.Button(self.feedback_frame, text='НЕТ — выбрать другой', command=lambda: self.feedback(False), state='disabled')
        self.feedback_btn_net.pack(side='left', padx=5)
        
        ttk.Button(frame, text='Выгрузить отчёт', command=self.export).pack(anchor='e', pady=5)
        ttk.Label(frame, text='Система носит рекомендательный характер', foreground='red').pack(side='left', pady=5)
    
    def browse(self):
        path = filedialog.askopenfilename(filetypes=[('Файлы', '*.docx *.pdf'), ('Все', '*.*')])
        if path:
            self.file_path = path
            self.text.delete(1.0, tk.END)
            self.text.insert(tk.END, f'Выбран: {os.path.basename(path)}\n\n')
    
    def classify(self):
        if not self.file_path:
            messagebox.showerror('Ошибка', 'Выберите файл!')
            return
        
        try:
            self.current_text = extract_text(self.file_path)
            if not self.current_text.strip():
                messagebox.showerror('Ошибка', 'Не удалось извлечь текст!')
                return
            
            # Пытаемся ML, если не получилось — fallback
            if self.classifier._trained:
                results = self.classifier.predict(self.current_text)
            else:
                results = self.classifier.fallback_classify(self.current_text)
            
            if not results:
                self.text.insert(tk.END, 'Не удалось определить типы РИД.\nПопробуйте описать РИД подробнее.\n')
                self.feedback_btn_da.config(state='disabled')
                self.feedback_btn_net.config(state='disabled')
                return
            
            self.current_results = results
            
            # Показываем результат
            self.text.insert(tk.END, generate_report(results))
            
            # Показываем кнопки обратной связи для топ-1
            if results:
                self.feedback_btn_da.config(state='normal')
                self.feedback_btn_net.config(state='normal')
                self.feedback_frame.pack(after=self.text, fill='x', pady=5)
            
        except Exception as e:
            messagebox.showerror('Ошибка', str(e))
    
    def feedback(self, is_correct):
        """Обработка обратной связи от эксперта"""
        if not self.current_results:
            return
        
        top_result = self.current_results[0]
        
        if is_correct:
            # Эксперт подтвердил — добавляем как правильный пример
            self.classifier.add_feedback(
                text=self.current_text,
                wrong_type=top_result['type'],
                correct_type=top_result['type'],
                is_correct=True
            )
            messagebox.showinfo('Спасибо!', 'Модель обучена на этом примере.\nРезультат будет точнее в следующий раз.')
        else:
            # Эксперт выбрал НЕТ — предлагаем выбрать правильный тип
            win = tk.Toplevel(self.root)
            win.title('Выберите правильный тип')
            win.geometry('400x300')
            win.transient(self.root)
            win.grab_set()
            
            ttk.Label(win, text='Модель ошиблась.\nВыберите правильный тип РИД:', font=('Arial', 11)).pack(pady=10)
            
            selected_type = [None]
            
            def select_type(type_id):
                selected_type[0] = type_id
                win.destroy()
            
            frame = ttk.Frame(win)
            frame.pack(fill='both', expand=True, padx=10, pady=5)
            
            for type_id, info in TYPE_INFO.items():
                ttk.Button(frame, text=info['name'], command=lambda t=type_id: select_type(t)).pack(fill='x', pady=2)
            
            def cancel_select():
                selected_type[0] = None
                win.destroy()
            
            ttk.Button(win, text='Отмена', command=cancel_select).pack(pady=5)
            
            # Ждём выбора
            self.root.wait_window(win)
            
            if selected_type[0]:
                self.classifier.add_feedback(
                    text=self.current_text,
                    wrong_type=top_result['type'],
                    correct_type=selected_type[0],
                    is_correct=False
                )
                messagebox.showinfo('Спасибо!', f'Модель научена: "{top_result["name"]}" → "{TYPE_INFO[selected_type[0]]["name"]}"\nРезультат будет точнее в следующий раз.')
                # Переклассифицируем
                self.classify()
    
    def export(self):
        content = self.text.get(1.0, tk.END)
        if not content.strip():
            messagebox.showwarning('Предупреждение', 'Нет результатов!')
            return
        
        path = filedialog.asksaveasfilename(defaultextension='.txt', filetypes=[('Текст', '*.txt')])
        if path:
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)
            messagebox.showinfo('Успех', f'Сохранено: {path}')

if __name__ == '__main__':
    root = tk.Tk()
    App(root)
    root.mainloop()
