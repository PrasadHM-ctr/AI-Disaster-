from datetime import datetime, timedelta
import jwt
from flask import current_app, request, jsonify
from functools import wraps
from flask_login import current_user
from werkzeug.exceptions import Unauthorized

def generate_token(user_id, token_type='access'):
    """Generate JWT token for a user"""
    if token_type == 'access':
        expires_in = current_app.config['JWT_ACCESS_TOKEN_EXPIRES']
    else:
        expires_in = current_app.config['JWT_REFRESH_TOKEN_EXPIRES']
    
    payload = {
        'user_id': user_id,
        'type': token_type,
        'exp': datetime.utcnow() + expires_in,
        'iat': datetime.utcnow(),
    }
    
    return jwt.encode(
        payload,
        current_app.config['JWT_SECRET_KEY'],
        algorithm='HS256'
    )

def verify_token(token):
    """Verify JWT token"""
    try:
        payload = jwt.decode(
            token,
            current_app.config['JWT_SECRET_KEY'],
            algorithms=['HS256']
        )
        return payload
    except jwt.ExpiredSignatureError:
        raise Unauthorized('Token has expired')
    except jwt.InvalidTokenError:
        raise Unauthorized('Invalid token')

def token_required(f):
    """Decorator to protect routes with JWT"""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        
        # Check for token in cookies
        if 'access_token' in request.cookies:
            token = request.cookies.get('access_token')
        # Or check in Authorization header
        elif 'Authorization' in request.headers:
            auth_header = request.headers.get('Authorization', '').split()
            if len(auth_header) == 2 and auth_header[0].lower() == 'bearer':
                token = auth_header[1]
        
        if not token:
            return jsonify({'error': 'Token is missing'}), 401
            
        try:
            data = verify_token(token)
            current_user = User.query.get(data['user_id'])
            if not current_user:
                return jsonify({'error': 'User not found'}), 401
        except Exception as e:
            return jsonify({'error': str(e)}), 401
            
        return f(current_user, *args, **kwargs)
    
    return decorated

def admin_required(f):
    """Decorator to restrict access to admin users"""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            return jsonify({'error': 'Admin access required'}), 403
        return f(*args, **kwargs)
    return decorated
