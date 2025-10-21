export type UserRole = 'user' | 'organizer' | 'office' | 'admin';

export interface AuthenticatedUser {
  id: number;
  kkp_id: string;
  full_name: string | null;
  role: UserRole;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: 'bearer';
  expires_at: string;
}

