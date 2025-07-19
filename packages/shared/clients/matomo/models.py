from typing import Optional, Dict, Any, List
from pydantic import BaseModel
from datetime import datetime

class MatomoSiteInfo(BaseModel):
    idsite: int
    name: str
    main_url: str
    ts_created: Optional[datetime] = None
    timezone: Optional[str] = None
    currency: Optional[str] = None
    group: Optional[str] = None
    type: Optional[str] = None

class MatomoVisitData(BaseModel):
    nb_visits: int
    nb_uniq_visitors: int
    nb_pageviews: int
    nb_actions: int
    max_actions: int
    bounce_count: int
    sum_visit_length: int
    avg_time_on_site: float
    nb_conversions: Optional[int] = None
    revenue: Optional[float] = None

class MatomoGoalData(BaseModel):
    idgoal: int
    name: str
    description: Optional[str] = None
    match_attribute: str
    pattern: str
    pattern_type: str
    case_sensitive: bool
    allow_multiple: bool
    revenue: float
    deleted: bool

class MatomoReportResponse(BaseModel):
    data: List[Dict[str, Any]]
    metadata: Optional[Dict[str, Any]] = None
    
class MatomoPeriodData(BaseModel):
    date: str
    period: str
    visits: Optional[MatomoVisitData] = None
    goals: Optional[List[MatomoGoalData]] = None