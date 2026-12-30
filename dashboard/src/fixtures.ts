import type {
  Claim,
  ClaimSummary,
  Customer,
  Handler,
  Instructions,
  Policy,
  Step,
} from "./api";

export const queue: ClaimSummary[] = [
  {
    claim_id: "CLM-1001",
    customer_id: "CUS-3001",
    customer_name: "Maya Patel",
    claim_type: "trip_delay",
    summary: "Flight home canceled by the airline",
    amount_claimed: 420,
    submitted_on: "2026-06-24",
    status: "decided",
    decision: "approve",
    payout: 420,
  },
  {
    claim_id: "CLM-1002",
    customer_id: "CUS-3002",
    customer_name: "Daniel Okafor",
    claim_type: "baggage",
    summary: "Suitcase lost on a connecting flight",
    amount_claimed: 1150,
    submitted_on: "2026-07-20",
    status: "awaiting_sign_off",
    decision: "approve",
    payout: 1150,
  },
  {
    claim_id: "CLM-1003",
    customer_id: "CUS-3003",
    customer_name: "Lena Fischer",
    claim_type: "emergency_medical",
    summary: "Hospital visit abroad after a fall",
    amount_claimed: 3800,
    submitted_on: "2026-07-06",
    status: "in_progress",
    decision: null,
    payout: null,
  },
  {
    claim_id: "CLM-1004",
    customer_id: "CUS-3004",
    customer_name: "Tom Becker",
    claim_type: "baggage_delay",
    summary: "Checked bag arrived 31 hours late",
    amount_claimed: 186,
    submitted_on: "2026-07-10",
    status: "waiting",
    decision: null,
    payout: null,
  },
];

export const waitingClaim: Claim = {
  claim_id: "CLM-1001",
  policy_id: "POL-2001",
  customer_id: "CUS-3001",
  customer_name: "Maya Patel",
  claim_type: "trip_delay",
  submitted_on: "2026-06-24",
  incident_date: "2026-06-18",
  incident_location: "Rome, Italy",
  summary: "Flight home canceled by the airline",
  story: "My flight home from Rome was canceled.",
  items: [
    {
      description: "Airport hotel, one night",
      category: "accommodation",
      amount: 245,
    },
    { description: "Dinner and breakfast", category: "meals", amount: 95 },
  ],
  amount_claimed: 340,
  documents: [
    {
      name: "Meridian Air cancellation notice",
      type: "carrier_report",
      content: "Flight MA 611 was canceled because of crew availability.",
    },
  ],
  status: "waiting",
  decision: null,
  sign_off: null,
  payment: null,
};

export const policy: Policy = {
  policy_id: "POL-2001",
  customer_id: "CUS-3001",
  plan: "premium",
  add_ons: ["electronics_plus"],
  purchased_on: "2026-04-22",
  sold_through: "Meridian Air checkout",
  trip: {
    destination: "Rome, Italy",
    departs_on: "2026-06-10",
    returns_on: "2026-06-18",
    trip_cost: 3100,
  },
  travelers: ["Maya Patel"],
  status: "active",
};

export const customer: Customer = {
  customer_id: "CUS-3001",
  name: "Maya Patel",
  customer_since: "2023-04-11",
  previous_claims: [
    {
      claim_id: "CLM-0412",
      filed_on: "2024-08-19",
      incident_date: "2024-08-09",
      claim_type: "baggage_delay",
      summary: "Checked bag arrived 30 hours late in Lisbon",
      outcome: "approved",
      amount_paid: 140,
    },
  ],
};

export const handlers: Handler[] = [
  {
    handler_id: "HND-01",
    name: "Dana Whitfield",
    role: "Senior Claims Handler",
  },
  { handler_id: "HND-02", name: "Marcus Oyelaran", role: "Claims Handler" },
];

export const steps: Step[] = [
  {
    step_id: 1,
    kind: "tool_call",
    name: "get_claim",
    content: '{"claim_id": "CLM-1001"}',
    created_at: "2026-12-30T16:00:00+00:00",
  },
  {
    step_id: 2,
    kind: "tool_result",
    name: "get_claim",
    content:
      '{"claim_id":"CLM-1001","story":"My flight home from Rome was canceled."}',
    created_at: "2026-12-30T16:00:01+00:00",
  },
  {
    step_id: 3,
    kind: "message",
    name: "agent",
    content: "Approved and paid $420.00 under Section 3.",
    created_at: "2026-12-30T16:00:05+00:00",
  },
];

export const instructions: Instructions = {
  instructions:
    "# The UnderCover Agent\n\nYou are the UnderCover Agent.\n\n# UnderCover Travel Insurance: Policy Wording",
};
