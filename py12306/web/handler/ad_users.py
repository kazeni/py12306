# -*- coding: utf-8 -*-
"""
Active Directory User Management Web API Handler
"""
from flask import Blueprint, request
from flask.json import jsonify
from flask_jwt_extended import jwt_required

from py12306.auth.user_manager import ADUserManager
from py12306.config import Config

ad_users = Blueprint('ad_users', __name__)


@ad_users.route('/ad/enabled', methods=['GET'])
@jwt_required
def check_ad_enabled():
    """
    Check if Active Directory is enabled

    Returns:
        JSON response with AD status
    """
    return jsonify({
        'enabled': bool(Config().AD_ENABLED),
        'server': Config().AD_SERVER if Config().AD_ENABLED else None
    })


@ad_users.route('/ad/users', methods=['GET'])
@jwt_required
def list_users():
    """
    List all Active Directory users

    Returns:
        JSON response with list of users
    """
    if not Config().AD_ENABLED:
        return jsonify({'success': False, 'message': 'Active Directory未启用'}), 400

    user_manager = ADUserManager()
    users = user_manager.list_users()

    # Format user data
    formatted_users = []
    for user in users:
        formatted_users.append({
            'username': user['attributes'].get('sAMAccountName', [None])[0],
            'display_name': user['attributes'].get('displayName', [None])[0],
            'email': user['attributes'].get('mail', [None])[0],
            'first_name': user['attributes'].get('givenName', [None])[0],
            'last_name': user['attributes'].get('sn', [None])[0],
            'dn': user['dn']
        })

    return jsonify({
        'success': True,
        'users': formatted_users,
        'count': len(formatted_users)
    })


@ad_users.route('/ad/users/<username>', methods=['GET'])
@jwt_required
def get_user(username):
    """
    Get specific user information

    Args:
        username: Username to query

    Returns:
        JSON response with user information
    """
    if not Config().AD_ENABLED:
        return jsonify({'success': False, 'message': 'Active Directory未启用'}), 400

    user_manager = ADUserManager()
    user = user_manager.get_user(username)

    if not user:
        return jsonify({'success': False, 'message': f'用户 {username} 未找到'}), 404

    formatted_user = {
        'username': user['attributes'].get('sAMAccountName', [None])[0],
        'display_name': user['attributes'].get('displayName', [None])[0],
        'email': user['attributes'].get('mail', [None])[0],
        'first_name': user['attributes'].get('givenName', [None])[0],
        'last_name': user['attributes'].get('sn', [None])[0],
        'dn': user['dn']
    }

    return jsonify({
        'success': True,
        'user': formatted_user
    })


@ad_users.route('/ad/users', methods=['POST'])
@jwt_required
def create_user():
    """
    Create a new Active Directory user

    Request body:
        username: Username (required)
        password: Password (required)
        first_name: First name (required)
        last_name: Last name (required)
        email: Email address (optional)

    Returns:
        JSON response with creation result
    """
    if not Config().AD_ENABLED:
        return jsonify({'success': False, 'message': 'Active Directory未启用'}), 400

    data = request.json
    username = data.get('username')
    password = data.get('password')
    first_name = data.get('first_name')
    last_name = data.get('last_name')
    email = data.get('email')

    if not all([username, password, first_name, last_name]):
        return jsonify({
            'success': False,
            'message': '缺少必填字段：username, password, first_name, last_name'
        }), 400

    user_manager = ADUserManager()
    result = user_manager.create_user(
        username=username,
        password=password,
        first_name=first_name,
        last_name=last_name,
        email=email
    )

    status_code = 200 if result['success'] else 400
    return jsonify(result), status_code


@ad_users.route('/ad/users/<username>', methods=['PUT'])
@jwt_required
def update_user(username):
    """
    Update user attributes

    Args:
        username: Username to update

    Request body:
        Attributes to update (e.g., displayName, mail, etc.)

    Returns:
        JSON response with update result
    """
    if not Config().AD_ENABLED:
        return jsonify({'success': False, 'message': 'Active Directory未启用'}), 400

    data = request.json
    if not data:
        return jsonify({'success': False, 'message': '未提供更新数据'}), 400

    user_manager = ADUserManager()
    result = user_manager.update_user(username, data)

    status_code = 200 if result['success'] else 400
    return jsonify(result), status_code


@ad_users.route('/ad/users/<username>', methods=['DELETE'])
@jwt_required
def delete_user(username):
    """
    Delete a user from Active Directory

    Args:
        username: Username to delete

    Returns:
        JSON response with deletion result
    """
    if not Config().AD_ENABLED:
        return jsonify({'success': False, 'message': 'Active Directory未启用'}), 400

    user_manager = ADUserManager()
    result = user_manager.delete_user(username)

    status_code = 200 if result['success'] else 400
    return jsonify(result), status_code


@ad_users.route('/ad/users/<username>/enable', methods=['POST'])
@jwt_required
def enable_user(username):
    """
    Enable a user account

    Args:
        username: Username to enable

    Returns:
        JSON response with result
    """
    if not Config().AD_ENABLED:
        return jsonify({'success': False, 'message': 'Active Directory未启用'}), 400

    user_manager = ADUserManager()
    result = user_manager.enable_user(username)

    status_code = 200 if result['success'] else 400
    return jsonify(result), status_code


@ad_users.route('/ad/users/<username>/disable', methods=['POST'])
@jwt_required
def disable_user(username):
    """
    Disable a user account

    Args:
        username: Username to disable

    Returns:
        JSON response with result
    """
    if not Config().AD_ENABLED:
        return jsonify({'success': False, 'message': 'Active Directory未启用'}), 400

    user_manager = ADUserManager()
    result = user_manager.disable_user(username)

    status_code = 200 if result['success'] else 400
    return jsonify(result), status_code


@ad_users.route('/ad/users/<username>/reset-password', methods=['POST'])
@jwt_required
def reset_password(username):
    """
    Reset user password

    Args:
        username: Username to reset password for

    Request body:
        new_password: New password (required)

    Returns:
        JSON response with result
    """
    if not Config().AD_ENABLED:
        return jsonify({'success': False, 'message': 'Active Directory未启用'}), 400

    data = request.json
    new_password = data.get('new_password')

    if not new_password:
        return jsonify({'success': False, 'message': '缺少新密码'}), 400

    user_manager = ADUserManager()
    result = user_manager.reset_password(username, new_password)

    status_code = 200 if result['success'] else 400
    return jsonify(result), status_code
