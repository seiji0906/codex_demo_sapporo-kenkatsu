import { apiClient } from '../../lib/apiClient';

export interface UserImportSummary {
  total: number;
  created: number;
  updated: number;
  failed: number;
  results_csv: string;
}

export interface AdminUserSummary {
  id: number;
  kkp_id: string;
  full_name: string | null;
  name_kana: string | null;
  status: string;
  is_active: boolean;
  created_at: string;
  points_balance: number;
  recent_steps: number;
}

export interface AdminUserListResponse {
  total: number;
  items: AdminUserSummary[];
}

export interface FetchAdminUsersParams {
  kkp_id?: string;
  name?: string;
  status_filter?: string;
}

export const importUsersCsv = async (file: File): Promise<UserImportSummary> => {
  const formData = new FormData();
  formData.append('file', file);

  const { data } = await apiClient.post<UserImportSummary>('/admin/users/import', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });

  return data;
};

export const fetchAdminUsers = async (
  params: FetchAdminUsersParams,
): Promise<AdminUserListResponse> => {
  const queryParams: FetchAdminUsersParams = {};
  if (params.kkp_id) {
    queryParams.kkp_id = params.kkp_id;
  }
  if (params.name) {
    queryParams.name = params.name;
  }
  if (params.status_filter) {
    queryParams.status_filter = params.status_filter;
  }

  const { data } = await apiClient.get<AdminUserListResponse>('/admin/users', {
    params: queryParams,
  });
  return data;
};
