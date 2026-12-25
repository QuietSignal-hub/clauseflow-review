import type { Queue, Role, UserOut } from "../api/types";

const has = (user: UserOut | null | undefined, ...roles: Role[]) =>
  Boolean(user && user.roles.some((role) => roles.includes(role)));

export const canUpload = (user?: UserOut | null) => has(user, "Requester", "Reviewer", "Admin");
export const canViewReviews = (user?: UserOut | null) => has(user, "Reviewer", "Counsel", "Admin");
export const canPublishPlaybook = (user?: UserOut | null) => has(user, "Counsel", "Admin");
export const canViewAudit = (user?: UserOut | null) => has(user, "Counsel", "Admin");
export const isCounsel = (user?: UserOut | null) => has(user, "Counsel");

/** The queue a user works from: Counsel -> senior counsel, Reviewer -> contract manager. */
export function myQueue(user?: UserOut | null): Queue | null {
  if (has(user, "Counsel")) return "senior_counsel";
  if (has(user, "Reviewer")) return "contract_manager";
  return null;
}

const PERSONAS: Record<Role, string> = {
  Requester: "Procurement category manager: uploads supplier contracts and gets negotiation points back.",
  Reviewer: "Contract manager: reviews the AI's clause flags and decides on each one.",
  Counsel: "Senior counsel: owns the playbook and decides high-risk and escalated contracts.",
  Admin: "IT / platform admin: maintains the playbook and checks the audit log.",
};

export function personaDescription(user: UserOut): string {
  const role = user.roles[0];
  return role ? PERSONAS[role] : "Signed-in user";
}
