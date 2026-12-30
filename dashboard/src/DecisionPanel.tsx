import { useState, type SyntheticEvent } from "react";
import { postJson, type Claim, type Handler } from "./api";
import { money, moment } from "./format";
import { DecisionBadge } from "./parts";
import { usePolling } from "./usePolling";

interface Props {
  claim: Claim;
  onChange: () => void;
}

function SignOffForm({
  claim,
  payout,
  onChange,
}: Readonly<Props & { payout: number }>) {
  const { data: handlers } = usePolling<Handler[]>("/api/handlers", null);
  const [handlerId, setHandlerId] = useState("");
  const [failed, setFailed] = useState(false);

  const signOff = (event: SyntheticEvent<HTMLFormElement>) => {
    event.preventDefault();
    void postJson(`/api/claims/${claim.claim_id}/sign-off`, {
      handler_id: handlerId,
    }).then(onChange, () => {
      setFailed(true);
    });
  };

  return (
    <form className="sign-off" onSubmit={signOff}>
      <p>
        <span className="badge status-awaiting_sign_off">
          Waiting for sign-off
        </span>{" "}
        This payout is over the approval limit, so a handler signs it off before
        it&apos;s paid.
      </p>
      <div className="sign-off-controls">
        <label>
          Handler{" "}
          <select
            value={handlerId}
            onChange={(event) => {
              setHandlerId(event.target.value);
            }}
          >
            <option value="">Choose a handler</option>
            {handlers?.map((handler) => (
              <option key={handler.handler_id} value={handler.handler_id}>
                {handler.name}
              </option>
            ))}
          </select>
        </label>
        <button type="submit" disabled={!handlerId}>
          Sign off and pay {money(payout)}
        </button>
      </div>
      {failed && (
        <p className="notice" role="alert">
          The sign-off didn&apos;t go through. Please try again.
        </p>
      )}
    </form>
  );
}

function Payment({ claim, onChange }: Readonly<Props>) {
  if (claim.payment) {
    return (
      <p>
        <strong>Paid {money(claim.payment.amount)}</strong> on{" "}
        {moment(claim.payment.paid_at)}
        {claim.sign_off && `, signed off by ${claim.sign_off.handler_name}`}.
      </p>
    );
  }
  if (claim.status === "awaiting_sign_off" && claim.decision) {
    return (
      <SignOffForm
        claim={claim}
        payout={claim.decision.payout}
        onChange={onChange}
      />
    );
  }
  if (claim.decision?.decision === "approve") {
    return <p className="muted">Not paid yet.</p>;
  }
  return null;
}

export function DecisionPanel({ claim, onChange }: Readonly<Props>) {
  const { decision } = claim;
  return (
    <section className="panel" aria-labelledby="decision-heading">
      <h2 id="decision-heading">Decision</h2>
      {decision ? (
        <div className="decision">
          <div className="decision-line">
            <DecisionBadge decision={decision.decision} />
            <span className="payout mono">{money(decision.payout)}</span>
          </div>
          <p className="prose">{decision.reasons}</p>
          <p className="muted">
            {decision.policy_section}. Decided by the UnderCover Agent on{" "}
            {moment(decision.decided_at)}.
          </p>
          <Payment claim={claim} onChange={onChange} />
        </div>
      ) : (
        <p className="muted">
          {claim.status === "in_progress"
            ? "The agent is working on this claim."
            : "The agent hasn't worked this claim yet."}
        </p>
      )}
    </section>
  );
}
