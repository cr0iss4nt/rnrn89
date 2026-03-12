import json
from datetime import datetime
from flask import Flask, render_template, request, flash, redirect, url_for, jsonify
from flask_sqlalchemy import SQLAlchemy
from dotenv import load_dotenv
import os

app = Flask(__name__)
app.secret_key = 'hehehe'

load_dotenv()

app.config['SQLALCHEMY_DATABASE_URI'] = f'mysql+pymysql://{os.getenv("USERNAME")}:{os.getenv("PASSWORD")}@{os.getenv("DB_HOST")}/{os.getenv("DB_NAME")}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)


class Entry(db.Model):
    __tablename__ = 'entries'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    date = db.Column(db.DateTime, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'date': self.date.strftime('%Y-%m-%d %H:%M:%S')
        }


with app.app_context():
    db.create_all()


def validate_item(item):
    if 'name' not in item or 'date' not in item:
        return False, 'Отсутствует ключ name или date'

    name = item['name']
    date_str = item['date']

    if not isinstance(name, str) or len(name) >= 50:
        return False, 'Поле name должно быть строкой длиной менее 50 символов'

    try:
        dt = datetime.strptime(date_str, '%Y-%m-%d_%H:%M')
    except (ValueError, TypeError):
        return False, 'Неверный формат даты. Ожидается YYYY-MM-DD_HH:mm'

    return True, (name, dt)


@app.route('/', methods=['GET', 'POST'])
def upload():
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('Файл не выбран', 'error')
            return redirect(request.url)

        file = request.files['file']
        if file.filename == '':
            flash('Файл не выбран', 'error')
            return redirect(request.url)

        try:
            content = file.read().decode('utf-8')
            data = json.loads(content)
        except Exception as e:
            flash(f'Ошибка чтения JSON: {str(e)}', 'error')
            return redirect(request.url)

        if not isinstance(data, list):
            flash('JSON должен содержать массив объектов', 'error')
            return redirect(request.url)

        valid_entries = []
        errors = []

        for idx, item in enumerate(data):
            if not isinstance(item, dict):
                errors.append(f'Элемент {idx} не является объектом')
                continue

            is_valid, result = validate_item(item)
            if not is_valid:
                errors.append(f'Элемент {idx}: {result}')
            else:
                valid_entries.append(result)

        if errors:
            for err in errors:
                flash(err, 'error')
            return redirect(request.url)

        if not valid_entries:
            flash('Нет валидных записей для сохранения', 'info')
            return redirect(request.url)

        for name, dt in valid_entries:
            entry = Entry(name=name, date=dt)
            db.session.add(entry)

        db.session.commit()
        flash(f'Успешно сохранено {len(valid_entries)} записей', 'success')
        return redirect(url_for('entries'))

    return render_template('upload.html')


@app.route('/api/entries')
def api_entries():
    entries = Entry.query.all()
    return jsonify([entry.to_dict() for entry in entries])


@app.route('/entries')
def entries():
    return render_template('entries.html')


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
