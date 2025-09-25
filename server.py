from typing import Union
import pydantic
from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

app = Flask("app")
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///advertisements.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['JSON_AS_ASCII'] = False  # Для корректной кириллицы

db = SQLAlchemy(app)


# Модель базы данных
class Advertisement(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow)
    owner = db.Column(db.String(50), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'date': self.date.isoformat(),
            'owner': self.owner
        }


# Обработка ошибок
class HTTPError(Exception):
    def __init__(self, status_code: int, message: Union[str, list, dict]):
        self.status_code = status_code
        self.message = message


@app.errorhandler(HTTPError)
def handle_invalid_usage(error):
    response = jsonify({'message': error.message})
    response.status_code = error.status_code
    return response


# Валидация
class CreateAdModel(pydantic.BaseModel):
    title: str
    description: str
    owner: str

    @pydantic.validator("title")
    def min_max_length(cls, value: str):
        if 1 > len(value) > 50:
            raise ValueError('Title should be from 1 to 50 characters')
        return value


def validate(unvalidated_data: dict, validation_model):
    try:
        return validation_model(**unvalidated_data).dict()
    except pydantic.ValidationError as er:
        raise HTTPError(400, er.errors())


# Роуты API
@app.route('/advertisements', methods=['POST'])
def create_advertisement():
    data = request.get_json()

    # Валидация
    try:
        validated_data = validate(data, CreateAdModel)
    except HTTPError as e:
        return jsonify({'error': str(e.message)}), e.status_code

    # Создание объявления
    advertisement = Advertisement(
        title=validated_data['title'],
        description=validated_data['description'],
        owner=validated_data['owner']
    )

    db.session.add(advertisement)
    db.session.commit()

    return jsonify(advertisement.to_dict()), 201


@app.route('/advertisements/<int:ad_id>', methods=['GET'])
def get_advertisement(ad_id):
    advertisement = Advertisement.query.get(ad_id)

    if not advertisement:
        return jsonify({'error': 'Advertisement not found'}), 404

    return jsonify(advertisement.to_dict()), 200


@app.route('/advertisements/<int:ad_id>', methods=['PUT'])
def update_advertisement(ad_id):
    advertisement = Advertisement.query.get(ad_id)

    if not advertisement:
        return jsonify({'error': 'Advertisement not found'}), 404

    data = request.get_json()

    if not data:
        return jsonify({'error': 'No data provided'}), 400

    # Валидация (частичное обновление)
    try:
        if 'title' in data or 'description' in data or 'owner' in data:
            # Создаем временные данные для валидации
            temp_data = {
                'title': data.get('title', advertisement.title),
                'description': data.get('description', advertisement.description),
                'owner': data.get('owner', advertisement.owner)
            }
            validated_data = validate(temp_data, CreateAdModel)
        else:
            return jsonify({'error': 'No valid fields to update'}), 400
    except HTTPError as e:
        return jsonify({'error': str(e.message)}), e.status_code

    # Обновление полей
    if 'title' in data:
        advertisement.title = data['title']
    if 'description' in data:
        advertisement.description = data['description']
    if 'owner' in data:
        advertisement.owner = data['owner']

    db.session.commit()

    return jsonify({
        'message': 'Advertisement updated successfully',
        'advertisement': advertisement.to_dict()
    }), 200


@app.route('/advertisements/<int:ad_id>', methods=['DELETE'])
def delete_advertisement(ad_id):
    advertisement = Advertisement.query.get(ad_id)

    if not advertisement:
        return jsonify({'error': 'Advertisement not found'}), 404

    db.session.delete(advertisement)
    db.session.commit()

    return jsonify({'message': 'Advertisement deleted successfully'}), 200


@app.route('/advertisements', methods=['GET'])
def get_all_advertisements():
    advertisements = Advertisement.query.all()
    return jsonify([ad.to_dict() for ad in advertisements]), 200


# Создание таблиц и запуск
with app.app_context():
    db.create_all()

if __name__ == '__main__':
    app.run(debug=True, port=5000)