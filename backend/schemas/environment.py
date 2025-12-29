"""
Marshmallow schemas for Environment API
"""
from marshmallow import Schema, fields, validate, ValidationError


class EnvironmentSchema(Schema):
    """Schema for environment creation/update"""
    name = fields.Str(required=True, validate=validate.Length(min=1, max=100))
    description = fields.Str(validate=validate.Length(max=1000), allow_none=True)
    vm_config = fields.Dict(allow_none=True)
    p6_config = fields.Dict(allow_none=True)


class EnvironmentResponseSchema(Schema):
    """Schema for environment response"""
    id = fields.Int()
    name = fields.Str()
    description = fields.Str(allow_none=True)
    status = fields.Str()
    vm_id = fields.Int(allow_none=True)
    vm_ip = fields.Str(allow_none=True)
    vm_hostname = fields.Str(allow_none=True)
    virtualmin_domain = fields.Str(allow_none=True)
    created_at = fields.DateTime()
    updated_at = fields.DateTime()


class UserSchema(Schema):
    """Schema for user creation/update"""
    username = fields.Str(required=True, validate=validate.Length(min=1, max=100))
    password = fields.Str(validate=validate.Length(min=8), load_only=True)
    role = fields.Str(validate=validate.OneOf(['admin', 'operator', 'viewer']))


