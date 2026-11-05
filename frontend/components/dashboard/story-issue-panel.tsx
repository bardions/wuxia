"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { ArrowUpRight, Check, CircleHelp } from "lucide-react";
import { Button } from "@/components/ui/button";
import { recordStoryIssueInteraction, type StoryIssueInteraction } from "@/lib/api";
import { AsyncStateNotice } from "@/components/ui/async-state-notice";
import type { Agent, StoryIssue } from "@/lib/types";
import { getStoryIssueViewModel, type StoryIssueThreadViewModel } from "./story-issue-view-model";

type StoryIssuePanelProps = {
  sectId?: string;
  issue?: StoryIssue;
  agents: Agent[];
  isPending: boolean;
  isError: boolean;
  isOnline: boolean;
  onRetry: () => void;
};

export function StoryIssuePanel({
  sectId,
  issue,
  agents,
  isPending,
  isError,
  isOnline,
  onRetry,
}: StoryIssuePanelProps) {
  const viewedSnapshot = useRef<string | null>(null);
  const [response, setResponse] = useState<{ snapshotId: string; clear: boolean } | null>(null);
  function track(interaction: StoryIssueInteraction) {
    if (!isOnline || !issue || !sectId) return;
    void recordStoryIssueInteraction(sectId, issue, interaction).catch(() => undefined);
  }
  useEffect(() => {
    if (!isOnline || !issue || !sectId || viewedSnapshot.current === issue.snapshot_id) return;
    viewedSnapshot.current = issue.snapshot_id;
    void recordStoryIssueInteraction(sectId, issue, "viewed").catch(() => undefined);
  }, [isOnline, issue, sectId]);
  const viewModel = issue ? getStoryIssueViewModel(issue, agents) : null;
  const isEmpty = viewModel
    && !viewModel.mainStory
    && viewModel.secondaryStories.length === 0
    && viewModel.characterUpdates.length === 0;

  return (
    <section
      aria-labelledby="story-issue-heading"
      className="mb-8 space-y-4 border-y border-[var(--border-strong)] py-5"
      data-testid="story-issue-panel"
    >
      <header className="flex flex-wrap items-baseline justify-between gap-2">
        <div>
          <p className="text-[10px] font-mono font-bold uppercase text-[var(--text-muted)]">
            Continuing situations
          </p>
          <h2 id="story-issue-heading" className="mt-1 font-serif text-xl font-bold text-[var(--text-primary)]">
            What remains unresolved?
          </h2>
        </div>
        {viewModel?.asOfDate && (
          <span className="text-xs text-[var(--text-muted)]">
            Simulation date {formatSimulationDate(viewModel.asOfDate)}
          </span>
        )}
      </header>

      {isPending && !issue && (
        <AsyncStateNotice
          kind={isOnline ? "loading" : "offline"}
          message={isOnline ? "Loading current situations…" : "Current situations are not available offline."}
        />
      )}
      {isError && (
        <AsyncStateNotice
          kind={issue ? "stale" : isOnline ? "error" : "offline"}
          message={issue
            ? "The refresh failed; the last recorded situations remain unchanged."
            : isOnline
              ? "Current situations could not be loaded."
              : "Current situations are not available offline."}
          onRetry={isOnline ? onRetry : undefined}
          retryLabel="Retry situations"
        />
      )}

      {isEmpty && !isError && (
        <p className="text-sm leading-relaxed text-[var(--text-secondary)]" data-testid="story-issue-quiet">
          No eligible unresolved situation is recorded in this snapshot. This does not mean the sect was inactive.
        </p>
      )}

      {viewModel?.mainStory && (
        <ThreadSummary story={viewModel.mainStory} label="Main situation" testId="story-issue-main" onInteraction={track} />
      )}

      {viewModel && viewModel.secondaryStories.length > 0 && (
        <section aria-labelledby="story-issue-secondary-heading" className="space-y-3">
          <h3 id="story-issue-secondary-heading" className="text-xs font-semibold text-[var(--text-secondary)]">
            Also developing
          </h3>
          <ul className="divide-y divide-[var(--border-subtle)]" data-testid="story-issue-secondary">
            {viewModel.secondaryStories.map((story) => (
              <li key={story.id} className="py-3 first:pt-0 last:pb-0">
                <ThreadSummary story={story} label={story.title} onInteraction={track} />
              </li>
            ))}
          </ul>
        </section>
      )}

      {viewModel && viewModel.characterUpdates.length > 0 && (
        <section aria-labelledby="story-issue-updates-heading" className="space-y-2 border-t border-[var(--border-subtle)] pt-3">
          <h3 id="story-issue-updates-heading" className="text-xs font-semibold text-[var(--text-secondary)]">
            People involved
          </h3>
          <ul className="flex flex-wrap gap-x-4 gap-y-2 text-sm" data-testid="story-issue-updates">
            {viewModel.characterUpdates.map((update) => (
              <li key={`${update.person.id}:${update.event.id}`} className="inline-flex items-center gap-2">
                <Link onClick={() => track("person_opened")} href={`/agents/${update.person.id}`} className="font-medium text-[var(--text-primary)] hover:underline">
                  {update.person.name || "Open person record"}
                </Link>
                <Link onClick={() => track("source_opened")} href={`/story-chains/${update.event.id}`} className="inline-flex min-h-9 items-center gap-1 text-xs text-[var(--text-secondary)] hover:underline">
                  Recorded update <ArrowUpRight className="h-3 w-3" aria-hidden="true" />
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}

      {viewModel?.hasUnresolvedPeople && (
        <p className="text-xs text-[var(--text-muted)]" data-testid="story-issue-partial-people">
          Some person details are unavailable; recorded event facts remain linked.
        </p>
      )}
      {issue && viewModel?.mainStory && (
        <fieldset className="flex flex-wrap items-center gap-2 border-t border-[var(--border-subtle)] pt-3">
          <legend className="text-xs text-[var(--text-muted)]">Was this account clear? (Optional)</legend>
          {[true, false].map((clear) => (
            <Button
              key={String(clear)}
              intent="outline"
              size="sm"
              disabled={!isOnline}
              aria-pressed={response?.snapshotId === issue.snapshot_id && response.clear === clear}
              onClick={() => {
                if (response?.snapshotId === issue.snapshot_id) return;
                setResponse({ snapshotId: issue.snapshot_id, clear });
                track(clear ? "comprehension_clear" : "comprehension_unclear");
              }}
            >
              {clear ? <Check className="h-4 w-4" aria-hidden="true" /> : <CircleHelp className="h-4 w-4" aria-hidden="true" />}
              {clear ? "Clear" : "Unclear"}
            </Button>
          ))}
        </fieldset>
      )}
    </section>
  );
}

function ThreadSummary({
  story,
  label,
  testId,
  onInteraction,
}: {
  story: StoryIssueThreadViewModel;
  label: string;
  testId?: string;
  onInteraction: (interaction: StoryIssueInteraction) => void;
}) {
  return (
    <article className="space-y-2" data-testid={testId}>
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h3 className="font-serif text-base font-semibold text-[var(--text-primary)]">{label}</h3>
        <time dateTime={story.occurredAt} className="text-xs text-[var(--text-muted)]">
          {formatOccurredAt(story.occurredAt)}
        </time>
      </div>
      {story.question && (
        <p className="flex gap-2 text-sm leading-relaxed text-[var(--text-primary)]">
          <CircleHelp className="mt-0.5 h-4 w-4 shrink-0 text-[var(--text-muted)]" aria-hidden="true" />
          <span>{story.question}</span>
        </p>
      )}
      {story.people.length > 0 && (
        <ul className="flex flex-wrap gap-x-3 gap-y-1 text-sm">
          {story.people.map((person) => (
            <li key={person.id}>
              <Link onClick={() => onInteraction("person_opened")} href={`/agents/${person.id}`} className="font-medium text-[var(--text-primary)] hover:underline">
                {person.name || "Open person record"}
              </Link>
            </li>
          ))}
        </ul>
      )}
      <nav aria-label={`${label} source events`} className="flex flex-wrap gap-x-3 gap-y-1 text-xs">
        {story.events.map((event, index) => (
          <Link onClick={() => onInteraction("source_opened")} key={event.id} href={`/story-chains/${event.id}`} className="inline-flex min-h-9 items-center gap-1 text-[var(--text-secondary)] hover:underline">
            {story.events.length === 1 ? "View recorded event" : index === 0 ? "Opening event" : "Latest event"}
            <ArrowUpRight className="h-3 w-3" aria-hidden="true" />
          </Link>
        ))}
      </nav>
    </article>
  );
}

function formatSimulationDate(value: string): string {
  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "numeric",
    timeZone: "UTC",
  }).format(new Date(`${value}T00:00:00Z`));
}

function formatOccurredAt(value: string): string {
  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "numeric",
    timeZone: "UTC",
  }).format(new Date(value));
}