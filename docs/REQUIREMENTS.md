# Requirements

## Features
1. Users can join (by invite code) and leave a group.
2. Members can add an expense in a group.
3. An expense is settled share by share, by the debtor or the payer.
4. Splits: **equal** (leftover cents go to the first participants in join order), **percentage** (must total exactly 100; leftover cents go to the first participants with a non-zero percentage), **exact** (must total the amount).
5. A member cannot leave while any unsettled share involves them, as debtor or payer.
6. One-on-one expenses work outside any group and are visible only to the two people.
7. Adding or settling an expense notifies the other people involved (not the person acting). Unread count and mark-as-read are provided.

## Added in 1.1.0
- The payer, creator or group owner can edit an expense. Once anyone has paid back, only the description can change until that is undone (payer or owner).
- Each group has an owner. People added by name cannot log in. Ownership passes to the next member when the owner leaves.
- Invite links (`/join/<code>`) let people join after logging in.
- A bill link (`/bill/<token>`) is off by default. When on, anyone holding it can read that bill's description, names, amounts and status without logging in. It can be turned off.

- Any member can type new names and their shares on a bill. Everyone in the group sees every bill.
- Joining changes no bill. When joining, a person may claim a typed name as their own, which moves that name's bills to their account; the group is notified. Anyone with the invite can claim any typed name, so share invites only with people you trust.
- The debtor marks their own share paid; the payer can mark or undo it. The bill's creator or group owner acts for typed names.
- The group page shows a trip summary.

## Accounts
- User ID: 3-20 letters, digits, underscores; case-insensitive; stored lowercase.
- Display name (up to 50 characters) and unique email.
- Password: at least 8 characters, stored only as a Werkzeug hash.
- Log in with user ID or email.
- Login failures always say "Invalid user ID or password".
- Every page except the policy pages, the home page (`/` when logged out, with example data only), login, sign-up, invite links (which lead to login) and shared bill links requires login.
- Only members can view or change a group; notifications are private.

## Rules
Money is integer cents. Forms are validated on the server. Each group has a "Settle up" view with the fewest payments that clear all debts.

## Known limits
- No deleting expenses; no password reset; no login rate limiting.
- Payments are recorded by settling shares. The "Settle up" plan is advice: when it routes money between people differently from the original shares, settle the original shares once everyone has paid.
- Single currency. The exact-minimum search covers up to 16 people with non-zero balances; larger groups use a greedy plan.
