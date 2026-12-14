export type ProfileType = 'player' | 'coach' | 'association' | 'super_admin';
export type VerificationStatus = 'pending' | 'verified' | 'rejected';
export type DominantSide = 'lefty' | 'righty' | 'ambidextrous';
export type RollballPosition = 'forward' | 'goalie' | 'defender' | 'snatcher';
export type GenderChoice = 'male' | 'female' | 'other';
export type OrgLevelCode = 'club' | 'district' | 'state' | 'national';
export type TournamentStatus = 'draft' | 'published' | 'closed';

export interface UserSummary {
  id: string;
  email: string;
  display_name: string;
  is_email_verified: boolean;
  status: string;
}

export interface RoleAssignmentSummary {
  role_code: string;
  role_name: string;
  organization_id: string | null;
  organization_name: string | null;
  organization_level: string | null;
}

export interface OtpChallengeResponse {
  challenge_token: string;
  purpose: 'signup_email_otp';
  expires_in_seconds: number;
  masked_email: string;
  message: string;
}

export interface AuthSessionResponse {
  access_token: string;
  token_type: 'bearer';
  expires_in: number;
  user: UserSummary;
  roles: RoleAssignmentSummary[];
  active_context: RoleAssignmentSummary | null;
  requires_profile_setup: boolean;
  profile_type: ProfileType | null;
  refresh_token: string | null;
}

export interface TokenRefreshResponse {
  access_token: string;
  token_type: 'bearer';
  expires_in: number;
  refresh_token: string | null;
}

export interface MeResponse {
  user: UserSummary;
  roles: RoleAssignmentSummary[];
  active_context: RoleAssignmentSummary | null;
  requires_profile_setup: boolean;
  profile_type: ProfileType | null;
}

export interface StateSummary {
  id: string;
  country_code: string;
  code: string;
  name: string;
}

export interface OrganizationTypeSummary {
  id: string;
  code: string;
  name: string;
  hierarchy_rank: number;
  approver_type_code: string | null;
}

export interface OrganizationDirectoryItem {
  id: string;
  name: string;
  org_type_code: string;
  org_type_name: string;
  hierarchy_rank: number;
  state_id: string | null;
  state_name: string | null;
  parent_org_id: string | null;
  city: string | null;
  verification_status: string;
}

export interface PlayerProfileUpsertRequest {
  full_name: string;
  date_of_birth: string;
  gender: GenderChoice;
  phone: string | null;
  height_cm: number;
  weight_kg: number;
  dominant_side: DominantSide;
  playing_positions: RollballPosition[];
  primary_position: RollballPosition;
  jersey_number: number | null;
  bio: string | null;
  guardian_name: string | null;
  guardian_consent: boolean;
  state_id: string;
  approver_org_id: string | null;
}

export interface CoachProfileUpsertRequest {
  full_name: string;
  date_of_birth: string | null;
  phone: string | null;
  experience_years: number;
  certifications: string | null;
  specialization: string | null;
  bio: string | null;
  state_id: string;
  approver_org_id: string | null;
}

export interface AssociationSubmitRequest {
  name: string;
  org_type_code: OrgLevelCode;
  state_id: string | null;
  parent_org_id: string | null;
  registration_number: string | null;
  city: string | null;
  contact_email: string;
  contact_phone: string | null;
}

export interface PlayerProfileResponse {
  id: string;
  user_id: string;
  full_name: string;
  date_of_birth: string;
  gender: string;
  phone: string | null;
  height_cm: number;
  weight_kg: number;
  dominant_side: string;
  playing_positions: string[];
  primary_position: string;
  jersey_number: number | null;
  bio: string | null;
  is_minor: boolean;
  guardian_name: string | null;
  guardian_consent: boolean;
  state_id: string;
  state_name: string;
  approver_org_id: string | null;
  approver_label: string;
  verification_status: VerificationStatus;
  rejection_reason: string | null;
  reviewed_at: string | null;
  created_at: string;
}

export interface CoachProfileResponse {
  id: string;
  user_id: string;
  full_name: string;
  date_of_birth: string | null;
  phone: string | null;
  experience_years: number;
  certifications: string | null;
  specialization: string | null;
  bio: string | null;
  state_id: string;
  state_name: string;
  approver_org_id: string | null;
  approver_label: string;
  verification_status: VerificationStatus;
  rejection_reason: string | null;
  reviewed_at: string | null;
  created_at: string;
}

export interface OrganizationSubmissionResponse {
  id: string;
  name: string;
  org_type_code: string;
  org_type_name: string;
  state_id: string | null;
  state_name: string | null;
  parent_org_id: string | null;
  approver_label: string;
  registration_number: string | null;
  city: string | null;
  contact_email: string;
  contact_phone: string | null;
  verification_status: VerificationStatus;
  rejection_reason: string | null;
  reviewed_at: string | null;
  created_at: string;
}

export interface MyProfilesResponse {
  player_profile: PlayerProfileResponse | null;
  coach_profile: CoachProfileResponse | null;
  organizations: OrganizationSubmissionResponse[];
}

export interface ApprovalQueueResponse {
  organizations: OrganizationSubmissionResponse[];
  players: PlayerProfileResponse[];
  coaches: CoachProfileResponse[];
}

export interface ApprovalDecisionResponse {
  target_type: 'organization' | 'player' | 'coach';
  target_id: string;
  verification_status: VerificationStatus;
  reason: string | null;
  reviewed_at: string;
}

export interface TournamentSummary {
  id: string;
  sport_id: string;
  sport_code: string;
  sport_name: string;
  title: string;
  level: string;
  host_location: string;
  start_date: string;
  end_date: string;
  registration_deadline: string | null;
  description: string | null;
  status: TournamentStatus;
  created_at: string;
}

export interface CreateTournamentRequest {
  title: string;
  host_location: string;
  start_date: string;
  end_date: string;
  registration_deadline?: string | null;
  description?: string | null;
  status?: 'draft' | 'published';
}
