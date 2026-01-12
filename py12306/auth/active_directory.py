# -*- coding: utf-8 -*-
"""
Active Directory Client Wrapper
Provides connection and operations for Active Directory via LDAP
"""
from ldap3 import Server, Connection, ALL, NTLM, SUBTREE
from ldap3.core.exceptions import LDAPException, LDAPBindError
from py12306.config import Config
from py12306.log.common_log import CommonLog


class ActiveDirectoryClient:
    """Active Directory LDAP Client"""

    def __init__(self):
        self.config = Config()
        self.server = None
        self.connection = None
        self.logger = CommonLog()
        self._initialize_server()

    def _initialize_server(self):
        """Initialize LDAP server connection"""
        try:
            ad_server = self.config.AD_SERVER
            if not ad_server:
                self.logger.add_quick_log(
                    CommonLog.MESSAGE_AD_SERVER_NOT_CONFIGURED
                ).flush()
                return

            self.server = Server(ad_server, get_info=ALL)
            self.logger.add_quick_log(
                CommonLog.MESSAGE_AD_SERVER_INITIALIZED.format(ad_server)
            ).flush()
        except Exception as e:
            self.logger.add_quick_log(
                CommonLog.MESSAGE_AD_SERVER_INIT_ERROR.format(str(e))
            ).flush()

    def connect(self, username=None, password=None, use_ssl=True):
        """
        Connect to Active Directory

        Args:
            username: AD username (format: DOMAIN\\username or username@domain.com)
            password: AD password
            use_ssl: Use SSL/TLS for connection

        Returns:
            bool: True if connection successful, False otherwise
        """
        try:
            if not self.server:
                self._initialize_server()

            # Use config credentials if not provided
            if not username:
                username = self.config.AD_USERNAME
            if not password:
                password = self.config.AD_PASSWORD

            # Format username with domain if needed
            if username and '@' not in username and '\\' not in username:
                domain = self.config.AD_DOMAIN
                username = f"{domain}\\{username}"

            self.connection = Connection(
                self.server,
                user=username,
                password=password,
                authentication=NTLM,
                auto_bind=True
            )

            self.logger.add_quick_log(
                CommonLog.MESSAGE_AD_CONNECTED.format(username)
            ).flush()
            return True

        except LDAPBindError as e:
            self.logger.add_quick_log(
                CommonLog.MESSAGE_AD_AUTH_FAILED.format(username, str(e))
            ).flush()
            return False
        except LDAPException as e:
            self.logger.add_quick_log(
                CommonLog.MESSAGE_AD_CONNECTION_ERROR.format(str(e))
            ).flush()
            return False
        except Exception as e:
            self.logger.add_quick_log(
                CommonLog.MESSAGE_AD_UNEXPECTED_ERROR.format(str(e))
            ).flush()
            return False

    def disconnect(self):
        """Disconnect from Active Directory"""
        if self.connection:
            try:
                self.connection.unbind()
                self.logger.add_quick_log(
                    CommonLog.MESSAGE_AD_DISCONNECTED
                ).flush()
            except Exception as e:
                self.logger.add_quick_log(
                    CommonLog.MESSAGE_AD_DISCONNECT_ERROR.format(str(e))
                ).flush()

    def search(self, search_base=None, search_filter='(objectClass=*)',
               attributes=None, search_scope=SUBTREE):
        """
        Search Active Directory

        Args:
            search_base: Base DN for search (defaults to config.AD_BASE_DN)
            search_filter: LDAP search filter
            attributes: List of attributes to retrieve
            search_scope: Search scope (SUBTREE, LEVEL, BASE)

        Returns:
            list: Search results
        """
        if not self.connection:
            self.logger.add_quick_log(
                CommonLog.MESSAGE_AD_NOT_CONNECTED
            ).flush()
            return []

        try:
            if not search_base:
                search_base = self.config.AD_BASE_DN

            self.connection.search(
                search_base=search_base,
                search_filter=search_filter,
                search_scope=search_scope,
                attributes=attributes or ['*']
            )

            results = []
            for entry in self.connection.entries:
                results.append({
                    'dn': entry.entry_dn,
                    'attributes': dict(entry.entry_attributes_as_dict)
                })

            self.logger.add_quick_log(
                CommonLog.MESSAGE_AD_SEARCH_COMPLETE.format(len(results))
            ).flush()
            return results

        except LDAPException as e:
            self.logger.add_quick_log(
                CommonLog.MESSAGE_AD_SEARCH_ERROR.format(str(e))
            ).flush()
            return []

    def add(self, dn, object_class, attributes=None):
        """
        Add an entry to Active Directory

        Args:
            dn: Distinguished Name for the new entry
            object_class: Object class(es) for the entry
            attributes: Dictionary of attributes

        Returns:
            bool: True if successful, False otherwise
        """
        if not self.connection:
            self.logger.add_quick_log(
                CommonLog.MESSAGE_AD_NOT_CONNECTED
            ).flush()
            return False

        try:
            if isinstance(object_class, str):
                object_class = [object_class]

            self.connection.add(
                dn=dn,
                object_class=object_class,
                attributes=attributes or {}
            )

            if self.connection.result['result'] == 0:
                self.logger.add_quick_log(
                    CommonLog.MESSAGE_AD_ENTRY_ADDED.format(dn)
                ).flush()
                return True
            else:
                self.logger.add_quick_log(
                    CommonLog.MESSAGE_AD_ADD_FAILED.format(
                        dn, self.connection.result['description']
                    )
                ).flush()
                return False

        except LDAPException as e:
            self.logger.add_quick_log(
                CommonLog.MESSAGE_AD_ADD_ERROR.format(dn, str(e))
            ).flush()
            return False

    def modify(self, dn, changes):
        """
        Modify an entry in Active Directory

        Args:
            dn: Distinguished Name of the entry to modify
            changes: Dictionary of changes (attribute: [(operation, [values])])

        Returns:
            bool: True if successful, False otherwise
        """
        if not self.connection:
            self.logger.add_quick_log(
                CommonLog.MESSAGE_AD_NOT_CONNECTED
            ).flush()
            return False

        try:
            self.connection.modify(dn=dn, changes=changes)

            if self.connection.result['result'] == 0:
                self.logger.add_quick_log(
                    CommonLog.MESSAGE_AD_ENTRY_MODIFIED.format(dn)
                ).flush()
                return True
            else:
                self.logger.add_quick_log(
                    CommonLog.MESSAGE_AD_MODIFY_FAILED.format(
                        dn, self.connection.result['description']
                    )
                ).flush()
                return False

        except LDAPException as e:
            self.logger.add_quick_log(
                CommonLog.MESSAGE_AD_MODIFY_ERROR.format(dn, str(e))
            ).flush()
            return False

    def delete(self, dn):
        """
        Delete an entry from Active Directory

        Args:
            dn: Distinguished Name of the entry to delete

        Returns:
            bool: True if successful, False otherwise
        """
        if not self.connection:
            self.logger.add_quick_log(
                CommonLog.MESSAGE_AD_NOT_CONNECTED
            ).flush()
            return False

        try:
            self.connection.delete(dn=dn)

            if self.connection.result['result'] == 0:
                self.logger.add_quick_log(
                    CommonLog.MESSAGE_AD_ENTRY_DELETED.format(dn)
                ).flush()
                return True
            else:
                self.logger.add_quick_log(
                    CommonLog.MESSAGE_AD_DELETE_FAILED.format(
                        dn, self.connection.result['description']
                    )
                ).flush()
                return False

        except LDAPException as e:
            self.logger.add_quick_log(
                CommonLog.MESSAGE_AD_DELETE_ERROR.format(dn, str(e))
            ).flush()
            return False

    def authenticate_user(self, username, password):
        """
        Authenticate a user against Active Directory

        Args:
            username: Username to authenticate
            password: Password to verify

        Returns:
            bool: True if authentication successful, False otherwise
        """
        try:
            # Create a temporary connection for authentication
            if '@' not in username and '\\' not in username:
                domain = self.config.AD_DOMAIN
                username = f"{domain}\\{username}"

            temp_conn = Connection(
                self.server,
                user=username,
                password=password,
                authentication=NTLM,
                auto_bind=True
            )

            temp_conn.unbind()
            self.logger.add_quick_log(
                CommonLog.MESSAGE_AD_USER_AUTHENTICATED.format(username)
            ).flush()
            return True

        except LDAPBindError:
            self.logger.add_quick_log(
                CommonLog.MESSAGE_AD_USER_AUTH_FAILED.format(username)
            ).flush()
            return False
        except Exception as e:
            self.logger.add_quick_log(
                CommonLog.MESSAGE_AD_AUTH_ERROR.format(username, str(e))
            ).flush()
            return False

    def __enter__(self):
        """Context manager entry"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.disconnect()
