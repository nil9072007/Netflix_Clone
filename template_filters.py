from datetime import datetime
from flask import Blueprint

filters_bp = Blueprint('filters', __name__)

@filters_bp.app_template_filter()
def now():
    return datetime.now()