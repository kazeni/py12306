# Active Directory Management Module

This module provides comprehensive Active Directory account management functionality for the py12306 system.

## Features

- **User Management**
  - Create, read, update, and delete user accounts
  - Enable/disable user accounts
  - Reset user passwords
  - List all users
  - Query user information

- **Group Management**
  - Create and delete security/distribution groups
  - Add/remove members from groups
  - List all groups
  - Query group membership
  - Get user's group memberships

- **LDAP Integration**
  - Secure LDAP/LDAPS connection support
  - NTLM authentication
  - Flexible search capabilities
  - Context manager support for connections

## Configuration

Add the following configuration to your `env.py` file:

```python
# Active Directory Configuration
AD_ENABLED = 1  # Set to 1 to enable AD integration
AD_SERVER = 'ldap://your-ad-server.domain.com'  # AD server URL
AD_DOMAIN = 'YOURDOMAIN'  # Domain name
AD_BASE_DN = 'dc=your,dc=domain,dc=com'  # Base DN for searches
AD_USERNAME = 'admin'  # Admin username for AD operations
AD_PASSWORD = 'password'  # Admin password
AD_USER_OU = 'CN=Users'  # Organizational Unit for users
AD_GROUP_OU = 'CN=Groups'  # Organizational Unit for groups
AD_SYNC_INTERVAL = 3600  # Sync interval in seconds (optional)
AD_ADMIN_GROUP = 'CN=Admins,OU=Groups,DC=your,DC=domain,DC=com'  # Admin group DN
AD_USER_GROUP = 'CN=Users,OU=Groups,DC=your,DC=domain,DC=com'  # User group DN
```

## Usage Examples

### Python API

#### User Management

```python
from py12306.auth.user_manager import ADUserManager

# Create user manager instance
user_mgr = ADUserManager()

# Create a new user
result = user_mgr.create_user(
    username='john.doe',
    password='SecurePass123!',
    first_name='John',
    last_name='Doe',
    email='john.doe@domain.com'
)

# Get user information
user = user_mgr.get_user('john.doe')

# List all users
users = user_mgr.list_users()

# Update user attributes
result = user_mgr.update_user('john.doe', {
    'mail': 'new.email@domain.com',
    'displayName': 'John M. Doe'
})

# Enable/disable user
result = user_mgr.enable_user('john.doe')
result = user_mgr.disable_user('john.doe')

# Reset password
result = user_mgr.reset_password('john.doe', 'NewPass123!')

# Delete user
result = user_mgr.delete_user('john.doe')
```

#### Group Management

```python
from py12306.auth.group_manager import ADGroupManager

# Create group manager instance
group_mgr = ADGroupManager()

# Create a new security group
result = group_mgr.create_group(
    group_name='Developers',
    description='Development Team',
    group_scope='GLOBAL',
    group_type='SECURITY'
)

# Get group information
group = group_mgr.get_group('Developers')

# List all groups
groups = group_mgr.list_groups()

# Add user to group
result = group_mgr.add_member('Developers', 'john.doe')

# Remove user from group
result = group_mgr.remove_member('Developers', 'john.doe')

# Get group members
result = group_mgr.get_group_members('Developers')
members = result['members']

# Get user's groups
result = group_mgr.get_user_groups('john.doe')
groups = result['groups']

# Delete group
result = group_mgr.delete_group('Developers')
```

#### Direct LDAP Operations

```python
from py12306.auth.active_directory import ActiveDirectoryClient

# Using context manager (recommended)
with ActiveDirectoryClient() as ad:
    if ad.connect():
        # Perform custom LDAP search
        results = ad.search(
            search_filter='(&(objectClass=user)(department=IT))',
            attributes=['sAMAccountName', 'mail', 'telephoneNumber']
        )

        # Authenticate a user
        is_valid = ad.authenticate_user('john.doe', 'password')

# Manual connection management
ad = ActiveDirectoryClient()
if ad.connect():
    # Custom LDAP operations
    ad.add(dn='CN=Test,CN=Users,DC=domain,DC=com',
           object_class='user',
           attributes={'sAMAccountName': 'test'})

    ad.modify(dn='CN=Test,CN=Users,DC=domain,DC=com',
             changes={'description': [('MODIFY_REPLACE', ['Updated description'])]})

    ad.delete(dn='CN=Test,CN=Users,DC=domain,DC=com')

    ad.disconnect()
```

### REST API Endpoints

All API endpoints require JWT authentication. Include the JWT token in the Authorization header:
```
Authorization: Bearer <your_jwt_token>
```

#### User Endpoints

- **Check AD Status**
  ```
  GET /ad/enabled
  ```

- **List Users**
  ```
  GET /ad/users
  ```

- **Get User**
  ```
  GET /ad/users/<username>
  ```

- **Create User**
  ```
  POST /ad/users
  Body: {
    "username": "john.doe",
    "password": "SecurePass123!",
    "first_name": "John",
    "last_name": "Doe",
    "email": "john.doe@domain.com"
  }
  ```

- **Update User**
  ```
  PUT /ad/users/<username>
  Body: {
    "mail": "new.email@domain.com",
    "displayName": "New Display Name"
  }
  ```

- **Delete User**
  ```
  DELETE /ad/users/<username>
  ```

- **Enable User**
  ```
  POST /ad/users/<username>/enable
  ```

- **Disable User**
  ```
  POST /ad/users/<username>/disable
  ```

- **Reset Password**
  ```
  POST /ad/users/<username>/reset-password
  Body: {
    "new_password": "NewSecurePass123!"
  }
  ```

#### Group Endpoints

- **List Groups**
  ```
  GET /ad/groups
  ```

- **Get Group**
  ```
  GET /ad/groups/<group_name>
  ```

- **Create Group**
  ```
  POST /ad/groups
  Body: {
    "group_name": "Developers",
    "description": "Development Team",
    "group_scope": "GLOBAL",
    "group_type": "SECURITY"
  }
  ```

- **Delete Group**
  ```
  DELETE /ad/groups/<group_name>
  ```

- **Get Group Members**
  ```
  GET /ad/groups/<group_name>/members
  ```

- **Add Member to Group**
  ```
  POST /ad/groups/<group_name>/members
  Body: {
    "username": "john.doe"
  }
  ```

- **Remove Member from Group**
  ```
  DELETE /ad/groups/<group_name>/members/<username>
  ```

- **Get User's Groups**
  ```
  GET /ad/users/<username>/groups
  ```

## Architecture

### Module Structure

```
py12306/auth/
├── __init__.py              # Module exports
├── active_directory.py      # Low-level LDAP client
├── user_manager.py          # User management operations
├── group_manager.py         # Group management operations
└── README.md               # This file
```

### Integration Points

1. **Configuration System**: AD settings are loaded from `Config()` singleton
2. **Logging System**: All operations are logged using `CommonLog`
3. **Web API**: REST endpoints in `web/handler/ad_users.py` and `web/handler/ad_groups.py`
4. **Cluster Support**: Configuration syncs across cluster nodes via Redis

## Security Considerations

1. **Credentials Storage**: Store AD credentials securely, consider using environment variables
2. **SSL/TLS**: Use LDAPS (port 636) for production environments
3. **Least Privilege**: Use a service account with minimal required permissions
4. **Password Policies**: Enforce strong password policies at the AD level
5. **Audit Logging**: All AD operations are logged for audit purposes
6. **API Authentication**: All web endpoints require JWT authentication

## Troubleshooting

### Connection Issues

If you encounter connection errors:
1. Verify AD_SERVER is accessible from the application server
2. Check firewall rules (LDAP: 389, LDAPS: 636)
3. Ensure credentials are correct
4. Verify DNS resolution for the AD server

### Authentication Failures

If authentication fails:
1. Check username format (use DOMAIN\\username or username@domain.com)
2. Verify user account is not locked or disabled
3. Check password expiration policies
4. Review AD security logs for detailed error information

### Search Issues

If searches return no results:
1. Verify AD_BASE_DN is correct
2. Check search filter syntax
3. Ensure the service account has read permissions
4. Review AD object permissions

## Dependencies

- **ldap3**: Python LDAP client library (automatically installed via requirements.txt)

## License

This module is part of the py12306 project and follows the same license terms.
