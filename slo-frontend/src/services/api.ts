const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8080';

interface ApiResponse<T> {
  data?: T;
  error?: string;
}

async function fetchApi<T>(endpoint: string): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${endpoint}`);
  
  if (!response.ok) {
    throw new Error(`API error: ${response.statusText}`);
  }
  
  return response.json();
}

export async function fetchDepartmentReliability() {
  return fetchApi('/api/v1/department/reliability');
}

export async function fetchProjects() {
  return fetchApi('/api/v1/projects');
}

export async function fetchProjectDetail(projectId: number) {
  return fetchApi(`/api/v1/projects/${projectId}`);
}

export async function fetchProjectCUJs(projectId: number) {
  return fetchApi(`/api/v1/projects/${projectId}/cujs`);
}

export async function fetchCUJDetail(cujId: number) {
  return fetchApi(`/api/v1/cujs/${cujId}`);
}

export async function fetchCUJSLOs(cujId: number) {
  return fetchApi(`/api/v1/cujs/${cujId}/slos`);
}

export async function fetchActionItems(level: string, entityId?: number) {
  const query = entityId ? `?entity_id=${entityId}` : '';
  return fetchApi(`/api/v1/action-items/${level}${query}`);
}

export async function triggerDataCollection() {
  const response = await fetch(`${API_BASE_URL}/api/v1/collect`, {
    method: 'POST'
  });
  
  if (!response.ok) {
    throw new Error(`Collection failed: ${response.statusText}`);
  }
  
  return response.json();
}
