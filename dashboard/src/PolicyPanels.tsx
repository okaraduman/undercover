import type { Customer, Policy } from "./api";
import { addOn, day, money, words } from "./format";
import { usePolling } from "./usePolling";

export function PolicyPanel({ policyId }: Readonly<{ policyId: string }>) {
  const { data: policy } = usePolling<Policy>(
    `/api/policies/${policyId}`,
    null,
  );
  return (
    <section className="panel" aria-labelledby="policy-heading">
      <h2 id="policy-heading">Policy</h2>
      {policy && (
        <dl className="facts">
          <dt>Policy</dt>
          <dd className="mono">{policy.policy_id}</dd>
          <dt>Plan</dt>
          <dd>UnderCover {words(policy.plan)}</dd>
          <dt>Add-ons</dt>
          <dd>
            {policy.add_ons.length
              ? policy.add_ons.map(addOn).join(", ")
              : "None"}
          </dd>
          <dt>Bought</dt>
          <dd>
            {day(policy.purchased_on)}, through {policy.sold_through}
          </dd>
          <dt>Trip</dt>
          <dd>
            {policy.trip.destination}, {day(policy.trip.departs_on)} to{" "}
            {day(policy.trip.returns_on)}
          </dd>
          <dt>Trip cost</dt>
          <dd className="mono">{money(policy.trip.trip_cost)}</dd>
          <dt>Travelers</dt>
          <dd>{policy.travelers.join(", ")}</dd>
        </dl>
      )}
    </section>
  );
}

export function HistoryPanel({ customerId }: Readonly<{ customerId: string }>) {
  const { data: customer } = usePolling<Customer>(
    `/api/customers/${customerId}`,
    null,
  );
  return (
    <section className="panel" aria-labelledby="history-heading">
      <h2 id="history-heading">Claim history</h2>
      {customer && (
        <>
          <p className="muted">
            {customer.name}, a customer since {day(customer.customer_since)}.
          </p>
          {customer.previous_claims.length ? (
            <ul className="history">
              {customer.previous_claims.map((previous) => (
                <li key={previous.claim_id}>
                  <span className="mono">{previous.claim_id}</span>{" "}
                  {words(previous.claim_type)}, filed {day(previous.filed_on)}:{" "}
                  {previous.summary}. {words(previous.outcome)},{" "}
                  {money(previous.amount_paid)} paid.
                </li>
              ))}
            </ul>
          ) : (
            <p>No earlier claims.</p>
          )}
        </>
      )}
    </section>
  );
}
