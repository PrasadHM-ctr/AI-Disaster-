from flask import Blueprint, jsonify, request
from app.utils.auth import token_required
from app.models.user import User
from app import db

# Create blueprint
main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    return jsonify({'message': 'Welcome to Disaster Prediction API'})

@main_bp.route('/protected')
@token_required
def protected_route(current_user):
    return jsonify({
        'message': f'Welcome {current_user.name}! This is a protected route.',
        'user': current_user.to_dict()
    })

@main_bp.route('/profile', methods=['GET', 'PUT'])
@token_required
def user_profile(current_user):
    if request.method == 'GET':
        return jsonify({'user': current_user.to_dict()})
    
    # Handle profile update
    data = request.get_json()
    
    if 'name' in data:
        current_user.name = data['name'].strip()
    
    if 'password' in data and data['password']:
        current_user.set_password(data['password'])
    
    db.session.commit()
    
    return jsonify({
        'message': 'Profile updated successfully',
        'user': current_user.to_dict()
    })

@main_bp.route('/users', methods=['GET'])
@token_required
def get_users(current_user):
    # Only allow admin to access all users
    if not current_user.is_admin:
        return jsonify({'error': 'Admin access required'}), 403
    
    users = User.query.all()
    return jsonify({
        'users': [user.to_dict() for user in users]
    })
