def get_all_incidents(status: str = None, limit: int = 50, service_name: str = None):
    return []

def get_incident(incident_id: str):
    return {"id": incident_id, "status": "stub"} 

def resolve_incident(incident_id: str, body):
    return {"id": incident_id, "status": "stub"}