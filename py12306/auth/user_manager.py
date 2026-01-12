# -*- coding: utf-8 -*-
"""
Active Directory User Manager
Handles user account creation, modification, deletion, and queries
"""
from ldap3 import MODIFY_ADD, MODIFY_REPLACE, MODIFY_DELETE
from py12306.auth.active_directory import ActiveDirectoryClient
from py12306.config import Config
from py12306.log.common_log import CommonLog


class ADUserManager:
    """Active Directory User Management"""

    def __init__(self):
        self.ad_client = ActiveDirectoryClient()
        self.config = Config()
        self.logger = CommonLog()

    def create_user(self, username, password, first_name, last_name,
                    email=None, ou=None, additional_attributes=None):
        """
        Create a new user in Active Directory

        Args:
            username: Username (sAMAccountName)
            password: User password
            first_name: User's first name
            last_name: User's last name
            email: User's email address
            ou: Organizational Unit (defaults to config.AD_USER_OU)
            additional_attributes: Dictionary of additional attributes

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
                ou = self.config.AD_USER_OU or 'CN=Users'
            base_dn = self.config.AD_BASE_DN
            cn = f"{first_name} {last_name}"
            dn = f"CN={cn},{ou},{base_dn}"

            # Build user attributes
            attributes = {
                'givenName': first_name,
                'sn': last_name,
                'sAMAccountName': username,
                'userPrincipalName': f"{username}@{self.config.AD_DOMAIN}",
                'displayName': cn,
            }

            if email:
                attributes['mail'] = email

            # Add additional attributes if provided
            if additional_attributes:
                attributes.update(additional_attributes)

            # Add user
            success = self.ad_client.add(
                dn=dn,
                object_class=['top', 'person', 'organizationalPerson', 'user'],
                attributes=attributes
            )

            if success:
                # Set password and enable account
                self._set_password(dn, password)
                self._enable_account(dn)

                self.logger.add_quick_log(
                    CommonLog.MESSAGE_AD_USER_CREATED.format(username, dn)
                ).flush()

                return {
                    'success': True,
                    'message': f'User {username} created successfully',
                    'dn': dn
                }
            else:
                return {
                    'success': False,
                    'message': f'Failed to create user {username}'
                }

        except Exception as e:
            self.logger.add_quick_log(
                CommonLog.MESSAGE_AD_USER_CREATE_ERROR.format(username, str(e))
            ).flush()
            return {
                'success': False,
                'message': f'Error creating user: {str(e)}'
            }
        finally:
            self.ad_client.disconnect()

    def get_user(self, username):
        """
        Get user information from Active Directory

        Args:
            username: Username to search for

        Returns:
            dict: User information or None if not found
        """
        try:
            if not self.ad_client.connect():
                return None

            search_filter = f"(&(objectClass=user)(sAMAccountName={username}))"
            results = self.ad_client.search(
                search_filter=search_filter,
                attributes=['*']
            )

            if results:
                return results[0]
            return None

        except Exception as e:
            self.logger.add_quick_log(
                CommonLog.MESSAGE_AD_USER_QUERY_ERROR.format(username, str(e))
            ).flush()
            return None
        finally:
            self.ad_client.disconnect()

    def list_users(self, search_filter=None, ou=None):
        """
        List all users in Active Directory

        Args:
            search_filter: Custom LDAP filter (optional)
            ou: Limit search to specific OU (optional)

        Returns:
            list: List of user objects
        """
        try:
            if not self.ad_client.connect():
                return []

            if not search_filter:
                search_filter = "(&(objectClass=user)(objectCategory=person))"

            search_base = f"{ou},{self.config.AD_BASE_DN}" if ou else None

            results = self.ad_client.search(
                search_base=search_base,
                search_filter=search_filter,
                attributes=['sAMAccountName', 'displayName', 'mail',
                           'givenName', 'sn', 'userAccountControl']
            )

            return results

        except Exception as e:
            self.logger.add_quick_log(
                CommonLog.MESSAGE_AD_USER_LIST_ERROR.format(str(e))
            ).flush()
            return []
        finally:
            self.ad_client.disconnect()

    def update_user(self, username, attributes):
        """
        Update user attributes in Active Directory

        Args:
            username: Username to update
            attributes: Dictionary of attributes to update

        Returns:
            dict: {'success': bool, 'message': str}
        """
        try:
            if not self.ad_client.connect():
                return {
                    'success': False,
                    'message': 'Failed to connect to Active Directory'
                }

            # Get user DN
            user = self.get_user(username)
            if not user:
                return {
                    'success': False,
                    'message': f'User {username} not found'
                }

            dn = user['dn']

            # Build changes dictionary
            changes = {}
            for attr, value in attributes.items():
                changes[attr] = [(MODIFY_REPLACE, [value])]

            success = self.ad_client.modify(dn, changes)

            if success:
                self.logger.add_quick_log(
                    CommonLog.MESSAGE_AD_USER_UPDATED.format(username)
                ).flush()
                return {
                    'success': True,
                    'message': f'User {username} updated successfully'
                }
            else:
                return {
                    'success': False,
                    'message': f'Failed to update user {username}'
                }

        except Exception as e:
            self.logger.add_quick_log(
                CommonLog.MESSAGE_AD_USER_UPDATE_ERROR.format(username, str(e))
            ).flush()
            return {
                'success': False,
                'message': f'Error updating user: {str(e)}'
            }
        finally:
            self.ad_client.disconnect()

    def delete_user(self, username):
        """
        Delete a user from Active Directory

        Args:
            username: Username to delete

        Returns:
            dict: {'success': bool, 'message': str}
        """
        try:
            if not self.ad_client.connect():
                return {
                    'success': False,
                    'message': 'Failed to connect to Active Directory'
                }

            # Get user DN
            user = self.get_user(username)
            if not user:
                return {
                    'success': False,
                    'message': f'User {username} not found'
                }

            dn = user['dn']
            success = self.ad_client.delete(dn)

            if success:
                self.logger.add_quick_log(
                    CommonLog.MESSAGE_AD_USER_DELETED.format(username)
                ).flush()
                return {
                    'success': True,
                    'message': f'User {username} deleted successfully'
                }
            else:
                return {
                    'success': False,
                    'message': f'Failed to delete user {username}'
                }

        except Exception as e:
            self.logger.add_quick_log(
                CommonLog.MESSAGE_AD_USER_DELETE_ERROR.format(username, str(e))
            ).flush()
            return {
                'success': False,
                'message': f'Error deleting user: {str(e)}'
            }
        finally:
            self.ad_client.disconnect()

    def enable_user(self, username):
        """
        Enable a user account in Active Directory

        Args:
            username: Username to enable

        Returns:
            dict: {'success': bool, 'message': str}
        """
        try:
            if not self.ad_client.connect():
                return {
                    'success': False,
                    'message': 'Failed to connect to Active Directory'
                }

            user = self.get_user(username)
            if not user:
                return {
                    'success': False,
                    'message': f'User {username} not found'
                }

            dn = user['dn']
            success = self._enable_account(dn)

            if success:
                return {
                    'success': True,
                    'message': f'User {username} enabled successfully'
                }
            else:
                return {
                    'success': False,
                    'message': f'Failed to enable user {username}'
                }

        except Exception as e:
            return {
                'success': False,
                'message': f'Error enabling user: {str(e)}'
            }
        finally:
            self.ad_client.disconnect()

    def disable_user(self, username):
        """
        Disable a user account in Active Directory

        Args:
            username: Username to disable

        Returns:
            dict: {'success': bool, 'message': str}
        """
        try:
            if not self.ad_client.connect():
                return {
                    'success': False,
                    'message': 'Failed to connect to Active Directory'
                }

            user = self.get_user(username)
            if not user:
                return {
                    'success': False,
                    'message': f'User {username} not found'
                }

            dn = user['dn']
            success = self._disable_account(dn)

            if success:
                return {
                    'success': True,
                    'message': f'User {username} disabled successfully'
                }
            else:
                return {
                    'success': False,
                    'message': f'Failed to disable user {username}'
                }

        except Exception as e:
            return {
                'success': False,
                'message': f'Error disabling user: {str(e)}'
            }
        finally:
            self.ad_client.disconnect()

    def reset_password(self, username, new_password):
        """
        Reset user password in Active Directory

        Args:
            username: Username to reset password for
            new_password: New password

        Returns:
            dict: {'success': bool, 'message': str}
        """
        try:
            if not self.ad_client.connect():
                return {
                    'success': False,
                    'message': 'Failed to connect to Active Directory'
                }

            user = self.get_user(username)
            if not user:
                return {
                    'success': False,
                    'message': f'User {username} not found'
                }

            dn = user['dn']
            success = self._set_password(dn, new_password)

            if success:
                self.logger.add_quick_log(
                    CommonLog.MESSAGE_AD_PASSWORD_RESET.format(username)
                ).flush()
                return {
                    'success': True,
                    'message': f'Password reset for user {username}'
                }
            else:
                return {
                    'success': False,
                    'message': f'Failed to reset password for user {username}'
                }

        except Exception as e:
            return {
                'success': False,
                'message': f'Error resetting password: {str(e)}'
            }
        finally:
            self.ad_client.disconnect()

    def _set_password(self, dn, password):
        """
        Set password for a user

        Args:
            dn: User's Distinguished Name
            password: New password

        Returns:
            bool: True if successful
        """
        try:
            # Encode password for AD
            encoded_password = f'"{password}"'.encode('utf-16-le')

            changes = {
                'unicodePwd': [(MODIFY_REPLACE, [encoded_password])]
            }

            return self.ad_client.modify(dn, changes)

        except Exception as e:
            self.logger.add_quick_log(
                CommonLog.MESSAGE_AD_PASSWORD_SET_ERROR.format(dn, str(e))
            ).flush()
            return False

    def _enable_account(self, dn):
        """
        Enable a user account

        Args:
            dn: User's Distinguished Name

        Returns:
            bool: True if successful
        """
        try:
            # Clear the ACCOUNTDISABLE flag (0x2)
            changes = {
                'userAccountControl': [(MODIFY_REPLACE, ['512'])]
            }
            return self.ad_client.modify(dn, changes)

        except Exception as e:
            self.logger.add_quick_log(
                CommonLog.MESSAGE_AD_ENABLE_ERROR.format(dn, str(e))
            ).flush()
            return False

    def _disable_account(self, dn):
        """
        Disable a user account

        Args:
            dn: User's Distinguished Name

        Returns:
            bool: True if successful
        """
        try:
            # Set the ACCOUNTDISABLE flag (0x2)
            changes = {
                'userAccountControl': [(MODIFY_REPLACE, ['514'])]
            }
            return self.ad_client.modify(dn, changes)

        except Exception as e:
            self.logger.add_quick_log(
                CommonLog.MESSAGE_AD_DISABLE_ERROR.format(dn, str(e))
            ).flush()
            return False
