import { useParams } from "react-router";
import type { Claim, Step } from "./api";
import { DecisionPanel } from "./DecisionPanel";
import { day, money, words } from "./format";
import { StatusBadge } from "./parts";
import { HistoryPanel, PolicyPanel } from "./PolicyPanels";
import { Steps } from "./Steps";
import { usePolling } from "./usePolling";

function ClaimDetails({ claim }: Readonly<{ claim: Claim }>) {
  return (
    <>
      <section className="panel" aria-labelledby="story-heading">
        <h2 id="story-heading">The customer&apos;s story</h2>
        <p className="prose">{claim.story}</p>
      </section>
      <section className="panel" aria-labelledby="items-heading">
        <h2 id="items-heading">Items claimed</h2>
        <table>
          <thead>
            <tr>
              <th>Item</th>
              <th>Category</th>
              <th className="amount">Amount</th>
            </tr>
          </thead>
          <tbody>
            {claim.items.map((item) => (
              <tr key={item.description}>
                <td>{item.description}</td>
                <td>{words(item.category)}</td>
                <td className="amount mono">{money(item.amount)}</td>
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr>
              <th colSpan={2}>Total claimed</th>
              <td className="amount mono">{money(claim.amount_claimed)}</td>
            </tr>
          </tfoot>
        </table>
      </section>
      <section className="panel" aria-labelledby="documents-heading">
        <h2 id="documents-heading">Documents</h2>
        <div className="documents">
          {claim.documents.map((document) => (
            <article className="document" key={document.name}>
              <h3>{document.name}</h3>
              <p className="muted">{words(document.type)}</p>
              <p className="prose">{document.content}</p>
            </article>
          ))}
        </div>
      </section>
    </>
  );
}

export function ClaimPage() {
  const { claimId = "" } = useParams();
  const path = `/api/claims/${claimId}`;
  const claim = usePolling<Claim>(path, 1000);
  const steps = usePolling<Step[]>(
    `${path}/steps`,
    claim.data?.status === "decided" ? null : 1000,
  );

  if (!claim.data) {
    return claim.failed ? (
      <p className="notice" role="alert">
        Claim {claimId} couldn&apos;t be loaded.
      </p>
    ) : null;
  }
  const { data } = claim;

  return (
    <>
      <div>
        <div className="claim-head">
          <h1 className="mono">{data.claim_id}</h1>
          <StatusBadge status={data.status} />
        </div>
        <p className="lead">{data.summary}</p>
        <p className="muted">
          {data.customer_name} · {words(data.claim_type)} ·{" "}
          {data.incident_location}, {day(data.incident_date)} · Submitted{" "}
          {day(data.submitted_on)}
        </p>
      </div>
      <DecisionPanel claim={data} onChange={claim.refresh} />
      <div className="columns">
        <div className="stack">
          <ClaimDetails claim={data} />
        </div>
        <div className="stack">
          <Steps steps={steps.data} />
          <PolicyPanel policyId={data.policy_id} />
          <HistoryPanel customerId={data.customer_id} />
        </div>
      </div>
    </>
  );
}
