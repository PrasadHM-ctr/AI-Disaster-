from flask import Blueprint, request, jsonify, make_response
from werkzeug.security import check_password_hash
from datetime import datetime
from app.models.user import User
from app import db
from app.utils.auth import generate_token, token_required

# Create blueprint
auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['POST'])
def register():
    """Register a new user"""
    data = request.get_json()
    
    # Validate input
    if not all(key in data for key in ['email', 'password', 'name']):
        return jsonify({'error': 'Missing required fields'}), 400
    
    email = data['email'].strip().lower()
    password = data['password']
    name = data['name'].strip()
    
    # Check if user already exists
    if User.query.filter_by(email=email).first():
        return jsonify({'error': 'Email already registered'}), 400
    
    try:
        # Create new user
        user = User(email=email, name=name, password=password)
        db.session.add(user)
        db.session.commit()
        
        # Generate tokens
        access_token = generate_token(user.id, 'access')
        refresh_token = generate_token(user.id, 'refresh')
        
        # Prepare response
        response = make_response(jsonify({
            'message': 'User registered successfully',
            'user': user.to_dict()
        }))
        
        # Set HTTP-only cookies
        response.set_cookie(
            'access_token',
            value=access_token,
            httponly=True,
            secure=False,  # Set to True in production
            samesite='Lax',
            max_age=3600  # 1 hour
        )
        
        response.set_cookie(
            'refresh_token',
            value=refresh_token,
            httponly=True,
            secure=False,  # Set to True in production
            samesite='Lax',
            max_age=2592000  # 30 days
        )
        
        return response
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@auth_bp.route('/login', methods=['POST'])
def login():
    """Login user and return JWT token"""
    data = request.get_json()
    
    if not data or not data.get('email') or not data.get('password'):
        return jsonify({'error': 'Email and password are required'}), 400
    
    user = User.query.filter_by(email=data['email'].lower()).first()
    
    if not user or not user.check_password(data['password']):
        return jsonify({'error': 'Invalid email or password'}), 401
    
    if not user.is_active:
        return jsonify({'error': 'Account is deactivated'}), 403
    
    # Update last login
    user.update_last_login()
    
    # Generate tokens
    access_token = generate_token(user.id, 'access')
    refresh_token = generate_token(user.id, 'refresh')
    
    # Prepare response
    response = make_response(jsonify({
        'message': 'Login successful',
        'user': user.to_dict()
    }))
    
    # Set HTTP-only cookies
    response.set_cookie(
        'access_token',
        value=access_token,
        httponly=True,
        secure=False,  # Set to True in production
        samesite='Lax',
        max_age=3600  # 1 hour
    )
    
    response.set_cookie(
        'refresh_token',
        value=refresh_token,
        httponly=True,
        secure=False,  # Set to True in production
        samesite='Lax',
        max_age=2592000  # 30 days
    )
    
    return response

@auth_bp.route('/logout', methods=['POST'])
@token_required
def logout(current_user):
    """Logout user by clearing cookies"""
    response = make_response(jsonify({'message': 'Successfully logged out'}))
    
    # Clear cookies
    response.delete_cookie('access_token')
    response.delete_cookie('refresh_token')
    
    return response

@auth_bp.route('/refresh', methods=['POST'])
def refresh():
    """Refresh access token using refresh token"""
    refresh_token = request.cookies.get('refresh_token')
    
    if not refresh_token:
        return jsonify({'error': 'Refresh token is missing'}), 401
    
    try:
        payload = verify_token(refresh_token)
        if payload['type'] != 'refresh':
            return jsonify({'error': 'Invalid token type'}), 401
            
        user = User.query.get(payload['user_id'])
        if not user or not user.is_active:
            return jsonify({'error': 'User not found or inactive'}), 401
            
        # Generate new access token
        access_token = generate_token(user.id, 'access')
        
        response = make_response(jsonify({
            'message': 'Token refreshed',
            'user': user.to_dict()
        }))
        
        response.set_cookie(
            'access_token',
            value=access_token,
            httponly=True,
            secure=False,
            samesite='Lax',
            max_age=3600
        )
        
        return response
        
    except Exception as e:
        return jsonify({'error': str(e)}), 401

@auth_bp.route('/me', methods=['GET'])
@token_required
def get_current_user(current_user):
    """Get current user's profile"""
    return jsonify({
        'user': current_user.to_dict()
    })
