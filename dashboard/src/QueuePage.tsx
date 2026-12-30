import { Link } from "react-router";
import type { ClaimSummary, Status } from "./api";
import { day, money, words } from "./format";
import { DecisionBadge, StatusBadge, Unreachable } from "./parts";
import { usePolling } from "./usePolling";

const STATUSES: Status[] = [
  "waiting",
  "in_progress",
  "awaiting_sign_off",
  "decided",
];

function Counts({ claims }: Readonly<{ claims: ClaimSummary[] }>) {
  return (
    <section className="counts" aria-label="Claims by state">
      {STATUSES.map((status) => (
        <div className="panel count" key={status}>
          <StatusBadge status={status} />
          <strong data-testid={`count-${status}`}>
            {claims.filter((claim) => claim.status === status).length}
          </strong>
        </div>
      ))}
    </section>
  );
}

function QueueRow({ claim }: Readonly<{ claim: ClaimSummary }>) {
  return (
    <tr>
      <td className="nowrap">
        <Link className="mono" to={`/claims/${claim.claim_id}`}>
          {claim.claim_id}
        </Link>
      </td>
      <td>{claim.customer_name}</td>
      <td>
        {words(claim.claim_type)}
        <div className="muted">{claim.summary}</div>
      </td>
      <td className="amount mono">{money(claim.amount_claimed)}</td>
      <td className="nowrap">{day(claim.submitted_on)}</td>
      <td>
        <StatusBadge status={claim.status} />
      </td>
      <td>{claim.decision && <DecisionBadge decision={claim.decision} />}</td>
      <td className="amount mono">
        {claim.payout === null ? "" : money(claim.payout)}
      </td>
    </tr>
  );
}

export function QueuePage() {
  const { data: claims, failed } = usePolling<ClaimSummary[]>(
    "/api/claims",
    2000,
  );

  return (
    <>
      <h1>Claims queue</h1>
      {failed && <Unreachable />}
      {claims && (
        <>
          <Counts claims={claims} />
          <section className="panel">
            <table>
              <thead>
                <tr>
                  <th>Claim</th>
                  <th>Customer</th>
                  <th>Type</th>
                  <th className="amount">Claimed</th>
                  <th>Submitted</th>
                  <th>State</th>
                  <th>Decision</th>
                  <th className="amount">Payout</th>
                </tr>
              </thead>
              <tbody>
                {claims.map((claim) => (
                  <QueueRow key={claim.claim_id} claim={claim} />
                ))}
              </tbody>
            </table>
          </section>
        </>
      )}
    </>
  );
}
