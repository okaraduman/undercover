import type { Step } from "./api";
import { moment } from "./format";

const ACTIONS: Partial<Record<string, string>> = {
  get_claim: "Read the claim",
  get_policy: "Read the policy",
  get_customer: "Read the claim history",
  decide_claim: "Recorded the decision",
  pay_claim: "Paid the claim",
};

function pretty(content: string): string {
  try {
    return JSON.stringify(JSON.parse(content), null, 2);
  } catch {
    return content;
  }
}

function StepBody({ step }: Readonly<{ step: Step }>) {
  if (step.kind === "message") {
    return <p className="prose step-message">{step.content}</p>;
  }
  if (step.kind === "tool_call") {
    return (
      <div>
        <strong>{ACTIONS[step.name] ?? step.name}</strong>{" "}
        <code className="mono muted args">{step.content}</code>
      </div>
    );
  }
  if (step.content.startsWith("Refused")) {
    return (
      <p className="prose">
        <span className="badge refused">Refused</span> {step.content}
      </p>
    );
  }
  return (
    <details>
      <summary>
        Result of <span className="mono">{step.name}</span>
      </summary>
      <pre className="code">{pretty(step.content)}</pre>
    </details>
  );
}

export function Steps({ steps }: Readonly<{ steps: Step[] | undefined }>) {
  return (
    <section className="panel" aria-labelledby="steps-heading">
      <h2 id="steps-heading">The agent&apos;s work</h2>
      {steps?.length ? (
        <ol className="steps">
          {steps.map((step) => (
            <li key={step.step_id} className="step">
              <time className="muted mono" dateTime={step.created_at}>
                {moment(step.created_at)}
              </time>
              <StepBody step={step} />
            </li>
          ))}
        </ol>
      ) : (
        <p className="muted">No steps yet.</p>
      )}
    </section>
  );
}
