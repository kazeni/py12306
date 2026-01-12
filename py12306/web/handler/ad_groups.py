# -*- coding: utf-8 -*-
"""
Active Directory Group Management Web API Handler
"""
from flask import Blueprint, request
from flask.json import jsonify
from flask_jwt_extended import jwt_required

from py12306.auth.group_manager import ADGroupManager
from py12306.config import Config

ad_groups = Blueprint('ad_groups', __name__)


@ad_groups.route('/ad/groups', methods=['GET'])
@jwt_required
def list_groups():
    """
    List all Active Directory groups

    Returns:
        JSON response with list of groups
    """
    if not Config().AD_ENABLED:
        return jsonify({'success': False, 'message': 'Active Directory未启用'}), 400

    group_manager = ADGroupManager()
    groups = group_manager.list_groups()

    # Format group data
    formatted_groups = []
    for group in groups:
        formatted_groups.append({
            'name': group['attributes'].get('sAMAccountName', [None])[0],
            'description': group['attributes'].get('description', [None])[0],
            'dn': group['dn'],
            'member_count': len(group['attributes'].get('member', []))
        })

    return jsonify({
        'success': True,
        'groups': formatted_groups,
        'count': len(formatted_groups)
    })


@ad_groups.route('/ad/groups/<group_name>', methods=['GET'])
@jwt_required
def get_group(group_name):
    """
    Get specific group information

    Args:
        group_name: Group name to query

    Returns:
        JSON response with group information
    """
    if not Config().AD_ENABLED:
        return jsonify({'success': False, 'message': 'Active Directory未启用'}), 400

    group_manager = ADGroupManager()
    group = group_manager.get_group(group_name)

    if not group:
        return jsonify({'success': False, 'message': f'组 {group_name} 未找到'}), 404

    formatted_group = {
        'name': group['attributes'].get('sAMAccountName', [None])[0],
        'description': group['attributes'].get('description', [None])[0],
        'dn': group['dn'],
        'member_count': len(group['attributes'].get('member', []))
    }

    return jsonify({
        'success': True,
        'group': formatted_group
    })


@ad_groups.route('/ad/groups', methods=['POST'])
@jwt_required
def create_group():
    """
    Create a new Active Directory group

    Request body:
        group_name: Group name (required)
        description: Group description (optional)
        group_scope: Group scope (GLOBAL, DOMAIN_LOCAL, UNIVERSAL) (optional, default: GLOBAL)
        group_type: Group type (SECURITY, DISTRIBUTION) (optional, default: SECURITY)

    Returns:
        JSON response with creation result
    """
    if not Config().AD_ENABLED:
        return jsonify({'success': False, 'message': 'Active Directory未启用'}), 400

    data = request.json
    group_name = data.get('group_name')
    description = data.get('description')
    group_scope = data.get('group_scope', 'GLOBAL')
    group_type = data.get('group_type', 'SECURITY')

    if not group_name:
        return jsonify({'success': False, 'message': '缺少必填字段：group_name'}), 400

    group_manager = ADGroupManager()
    result = group_manager.create_group(
        group_name=group_name,
        description=description,
        group_scope=group_scope,
        group_type=group_type
    )

    status_code = 200 if result['success'] else 400
    return jsonify(result), status_code


@ad_groups.route('/ad/groups/<group_name>', methods=['DELETE'])
@jwt_required
def delete_group(group_name):
    """
    Delete a group from Active Directory

    Args:
        group_name: Group name to delete

    Returns:
        JSON response with deletion result
    """
    if not Config().AD_ENABLED:
        return jsonify({'success': False, 'message': 'Active Directory未启用'}), 400

    group_manager = ADGroupManager()
    result = group_manager.delete_group(group_name)

    status_code = 200 if result['success'] else 400
    return jsonify(result), status_code


@ad_groups.route('/ad/groups/<group_name>/members', methods=['GET'])
@jwt_required
def get_group_members(group_name):
    """
    Get all members of a group

    Args:
        group_name: Group name to query

    Returns:
        JSON response with list of members
    """
    if not Config().AD_ENABLED:
        return jsonify({'success': False, 'message': 'Active Directory未启用'}), 400

    group_manager = ADGroupManager()
    result = group_manager.get_group_members(group_name)

    # Format member data
    if result['success']:
        formatted_members = []
        for member in result['members']:
            formatted_members.append({
                'username': member['attributes'].get('sAMAccountName', [None])[0],
                'display_name': member['attributes'].get('displayName', [None])[0],
                'email': member['attributes'].get('mail', [None])[0],
                'dn': member['dn']
            })
        result['members'] = formatted_members

    status_code = 200 if result['success'] else 400
    return jsonify(result), status_code


@ad_groups.route('/ad/groups/<group_name>/members', methods=['POST'])
@jwt_required
def add_member(group_name):
    """
    Add a member to a group

    Args:
        group_name: Group name

    Request body:
        username: Username to add (required)

    Returns:
        JSON response with result
    """
    if not Config().AD_ENABLED:
        return jsonify({'success': False, 'message': 'Active Directory未启用'}), 400

    data = request.json
    username = data.get('username')

    if not username:
        return jsonify({'success': False, 'message': '缺少必填字段：username'}), 400

    group_manager = ADGroupManager()
    result = group_manager.add_member(group_name, username)

    status_code = 200 if result['success'] else 400
    return jsonify(result), status_code


@ad_groups.route('/ad/groups/<group_name>/members/<username>', methods=['DELETE'])
@jwt_required
def remove_member(group_name, username):
    """
    Remove a member from a group

    Args:
        group_name: Group name
        username: Username to remove

    Returns:
        JSON response with result
    """
    if not Config().AD_ENABLED:
        return jsonify({'success': False, 'message': 'Active Directory未启用'}), 400

    group_manager = ADGroupManager()
    result = group_manager.remove_member(group_name, username)

    status_code = 200 if result['success'] else 400
    return jsonify(result), status_code


@ad_groups.route('/ad/users/<username>/groups', methods=['GET'])
@jwt_required
def get_user_groups(username):
    """
    Get all groups a user belongs to

    Args:
        username: Username to query

    Returns:
        JSON response with list of groups
    """
    if not Config().AD_ENABLED:
        return jsonify({'success': False, 'message': 'Active Directory未启用'}), 400

    group_manager = ADGroupManager()
    result = group_manager.get_user_groups(username)

    # Format group data
    if result['success']:
        formatted_groups = []
        for group in result['groups']:
            formatted_groups.append({
                'name': group['attributes'].get('sAMAccountName', [None])[0],
                'description': group['attributes'].get('description', [None])[0],
                'dn': group['dn']
            })
        result['groups'] = formatted_groups

    status_code = 200 if result['success'] else 400
    return jsonify(result), status_code
