# -*- coding: utf-8 -*-
"""
Active Directory Group Manager
Handles group creation, modification, deletion, and membership management
"""
from ldap3 import MODIFY_ADD, MODIFY_DELETE
from py12306.auth.active_directory import ActiveDirectoryClient
from py12306.config import Config
from py12306.log.common_log import CommonLog


class ADGroupManager:
    """Active Directory Group Management"""

    def __init__(self):
        self.ad_client = ActiveDirectoryClient()
        self.config = Config()
        self.logger = CommonLog()

    def create_group(self, group_name, description=None, ou=None,
                     group_scope='GLOBAL', group_type='SECURITY'):
        """
        Create a new group in Active Directory

        Args:
            group_name: Name of the group
            description: Group description
            ou: Organizational Unit (defaults to config.AD_GROUP_OU)
            group_scope: Group scope (GLOBAL, DOMAIN_LOCAL, UNIVERSAL)
            group_type: Group type (SECURITY, DISTRIBUTION)

        Returns:
            dict: {'success': bool, 'message': str, 'dn': str}
        """
        try:
            if not self.ad_client.connect():
                return {
                    'success': False,
                    'message': 'Failed to connect to Active Directory'
                }

            # Build DN
            if not ou:
                ou = self.config.AD_GROUP_OU or 'CN=Groups'
            base_dn = self.config.AD_BASE_DN
            dn = f"CN={group_name},{ou},{base_dn}"

            # Calculate groupType value
            group_type_value = self._get_group_type_value(group_scope, group_type)

            # Build group attributes
            attributes = {
                'sAMAccountName': group_name,
                'groupType': str(group_type_value),
            }

            if description:
                attributes['description'] = description

            # Add group
            success = self.ad_client.add(
                dn=dn,
                object_class=['top', 'group'],
                attributes=attributes
            )

            if success:
                self.logger.add_quick_log(
                    CommonLog.MESSAGE_AD_GROUP_CREATED.format(group_name, dn)
                ).flush()

                return {
                    'success': True,
                    'message': f'Group {group_name} created successfully',
                    'dn': dn
                }
            else:
                return {
                    'success': False,
                    'message': f'Failed to create group {group_name}'
                }

        except Exception as e:
            self.logger.add_quick_log(
                CommonLog.MESSAGE_AD_GROUP_CREATE_ERROR.format(group_name, str(e))
            ).flush()
            return {
                'success': False,
                'message': f'Error creating group: {str(e)}'
            }
        finally:
            self.ad_client.disconnect()

    def get_group(self, group_name):
        """
        Get group information from Active Directory

        Args:
            group_name: Group name to search for

        Returns:
            dict: Group information or None if not found
        """
        try:
            if not self.ad_client.connect():
                return None

            search_filter = f"(&(objectClass=group)(sAMAccountName={group_name}))"
            results = self.ad_client.search(
                search_filter=search_filter,
                attributes=['*']
            )

            if results:
                return results[0]
            return None

        except Exception as e:
            self.logger.add_quick_log(
                CommonLog.MESSAGE_AD_GROUP_QUERY_ERROR.format(group_name, str(e))
            ).flush()
            return None
        finally:
            self.ad_client.disconnect()

    def list_groups(self, search_filter=None, ou=None):
        """
        List all groups in Active Directory

        Args:
            search_filter: Custom LDAP filter (optional)
            ou: Limit search to specific OU (optional)

        Returns:
            list: List of group objects
        """
        try:
            if not self.ad_client.connect():
                return []

            if not search_filter:
                search_filter = "(objectClass=group)"

            search_base = f"{ou},{self.config.AD_BASE_DN}" if ou else None

            results = self.ad_client.search(
                search_base=search_base,
                search_filter=search_filter,
                attributes=['sAMAccountName', 'description', 'member',
                           'groupType', 'distinguishedName']
            )

            return results

        except Exception as e:
            self.logger.add_quick_log(
                CommonLog.MESSAGE_AD_GROUP_LIST_ERROR.format(str(e))
            ).flush()
            return []
        finally:
            self.ad_client.disconnect()

    def delete_group(self, group_name):
        """
        Delete a group from Active Directory

        Args:
            group_name: Group name to delete

        Returns:
            dict: {'success': bool, 'message': str}
        """
        try:
            if not self.ad_client.connect():
                return {
                    'success': False,
                    'message': 'Failed to connect to Active Directory'
                }

            # Get group DN
            group = self.get_group(group_name)
            if not group:
                return {
                    'success': False,
                    'message': f'Group {group_name} not found'
                }

            dn = group['dn']
            success = self.ad_client.delete(dn)

            if success:
                self.logger.add_quick_log(
                    CommonLog.MESSAGE_AD_GROUP_DELETED.format(group_name)
                ).flush()
                return {
                    'success': True,
                    'message': f'Group {group_name} deleted successfully'
                }
            else:
                return {
                    'success': False,
                    'message': f'Failed to delete group {group_name}'
                }

        except Exception as e:
            self.logger.add_quick_log(
                CommonLog.MESSAGE_AD_GROUP_DELETE_ERROR.format(group_name, str(e))
            ).flush()
            return {
                'success': False,
                'message': f'Error deleting group: {str(e)}'
            }
        finally:
            self.ad_client.disconnect()

    def add_member(self, group_name, username):
        """
        Add a user to a group

        Args:
            group_name: Name of the group
            username: Username to add

        Returns:
            dict: {'success': bool, 'message': str}
        """
        try:
            if not self.ad_client.connect():
                return {
                    'success': False,
                    'message': 'Failed to connect to Active Directory'
                }

            # Get group DN
            group = self.get_group(group_name)
            if not group:
                return {
                    'success': False,
                    'message': f'Group {group_name} not found'
                }

            # Get user DN
            from py12306.auth.user_manager import ADUserManager
            user_manager = ADUserManager()
            user = user_manager.get_user(username)
            if not user:
                return {
                    'success': False,
                    'message': f'User {username} not found'
                }

            group_dn = group['dn']
            user_dn = user['dn']

            # Add user to group
            changes = {
                'member': [(MODIFY_ADD, [user_dn])]
            }

            success = self.ad_client.modify(group_dn, changes)

            if success:
                self.logger.add_quick_log(
                    CommonLog.MESSAGE_AD_MEMBER_ADDED.format(username, group_name)
                ).flush()
                return {
                    'success': True,
                    'message': f'User {username} added to group {group_name}'
                }
            else:
                return {
                    'success': False,
                    'message': f'Failed to add user {username} to group {group_name}'
                }

        except Exception as e:
            self.logger.add_quick_log(
                CommonLog.MESSAGE_AD_MEMBER_ADD_ERROR.format(
                    username, group_name, str(e)
                )
            ).flush()
            return {
                'success': False,
                'message': f'Error adding member: {str(e)}'
            }
        finally:
            self.ad_client.disconnect()

    def remove_member(self, group_name, username):
        """
        Remove a user from a group

        Args:
            group_name: Name of the group
            username: Username to remove

        Returns:
            dict: {'success': bool, 'message': str}
        """
        try:
            if not self.ad_client.connect():
                return {
                    'success': False,
                    'message': 'Failed to connect to Active Directory'
                }

            # Get group DN
            group = self.get_group(group_name)
            if not group:
                return {
                    'success': False,
                    'message': f'Group {group_name} not found'
                }

            # Get user DN
            from py12306.auth.user_manager import ADUserManager
            user_manager = ADUserManager()
            user = user_manager.get_user(username)
            if not user:
                return {
                    'success': False,
                    'message': f'User {username} not found'
                }

            group_dn = group['dn']
            user_dn = user['dn']

            # Remove user from group
            changes = {
                'member': [(MODIFY_DELETE, [user_dn])]
            }

            success = self.ad_client.modify(group_dn, changes)

            if success:
                self.logger.add_quick_log(
                    CommonLog.MESSAGE_AD_MEMBER_REMOVED.format(username, group_name)
                ).flush()
                return {
                    'success': True,
                    'message': f'User {username} removed from group {group_name}'
                }
            else:
                return {
                    'success': False,
                    'message': f'Failed to remove user {username} from group {group_name}'
                }

        except Exception as e:
            self.logger.add_quick_log(
                CommonLog.MESSAGE_AD_MEMBER_REMOVE_ERROR.format(
                    username, group_name, str(e)
                )
            ).flush()
            return {
                'success': False,
                'message': f'Error removing member: {str(e)}'
            }
        finally:
            self.ad_client.disconnect()

    def get_group_members(self, group_name):
        """
        Get all members of a group

        Args:
            group_name: Name of the group

        Returns:
            dict: {'success': bool, 'members': list, 'message': str}
        """
        try:
            if not self.ad_client.connect():
                return {
                    'success': False,
                    'members': [],
                    'message': 'Failed to connect to Active Directory'
                }

            # Get group
            group = self.get_group(group_name)
            if not group:
                return {
                    'success': False,
                    'members': [],
                    'message': f'Group {group_name} not found'
                }

            # Extract member DNs
            members = []
            member_dns = group['attributes'].get('member', [])

            if member_dns:
                for member_dn in member_dns:
                    # Get user details
                    results = self.ad_client.search(
                        search_base=member_dn,
                        search_filter='(objectClass=*)',
                        attributes=['sAMAccountName', 'displayName', 'mail']
                    )
                    if results:
                        members.append(results[0])

            return {
                'success': True,
                'members': members,
                'message': f'Found {len(members)} members in group {group_name}'
            }

        except Exception as e:
            self.logger.add_quick_log(
                CommonLog.MESSAGE_AD_GROUP_MEMBERS_ERROR.format(
                    group_name, str(e)
                )
            ).flush()
            return {
                'success': False,
                'members': [],
                'message': f'Error retrieving group members: {str(e)}'
            }
        finally:
            self.ad_client.disconnect()

    def get_user_groups(self, username):
        """
        Get all groups a user belongs to

        Args:
            username: Username to query

        Returns:
            dict: {'success': bool, 'groups': list, 'message': str}
        """
        try:
            if not self.ad_client.connect():
                return {
                    'success': False,
                    'groups': [],
                    'message': 'Failed to connect to Active Directory'
                }

            # Get user
            from py12306.auth.user_manager import ADUserManager
            user_manager = ADUserManager()
            user = user_manager.get_user(username)

            if not user:
                return {
                    'success': False,
                    'groups': [],
                    'message': f'User {username} not found'
                }

            user_dn = user['dn']

            # Search for groups containing this user
            search_filter = f"(&(objectClass=group)(member={user_dn}))"
            groups = self.ad_client.search(
                search_filter=search_filter,
                attributes=['sAMAccountName', 'description', 'distinguishedName']
            )

            return {
                'success': True,
                'groups': groups,
                'message': f'User {username} is member of {len(groups)} groups'
            }

        except Exception as e:
            self.logger.add_quick_log(
                CommonLog.MESSAGE_AD_USER_GROUPS_ERROR.format(username, str(e))
            ).flush()
            return {
                'success': False,
                'groups': [],
                'message': f'Error retrieving user groups: {str(e)}'
            }
        finally:
            self.ad_client.disconnect()

    def _get_group_type_value(self, group_scope, group_type):
        """
        Calculate the groupType attribute value based on scope and type

        Args:
            group_scope: Group scope (GLOBAL, DOMAIN_LOCAL, UNIVERSAL)
            group_type: Group type (SECURITY, DISTRIBUTION)

        Returns:
            int: groupType value
        """
        # Base values for group type
        SECURITY_FLAG = -2147483648  # 0x80000000

        # Scope values
        SCOPE_VALUES = {
            'GLOBAL': 2,
            'DOMAIN_LOCAL': 4,
            'UNIVERSAL': 8
        }

        scope_value = SCOPE_VALUES.get(group_scope.upper(), 2)  # Default to GLOBAL

        if group_type.upper() == 'SECURITY':
            return SECURITY_FLAG | scope_value
        else:
            return scope_value
