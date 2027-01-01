import seaborn as sns
import pandas as pd
import features
import state


def _generate_publication_plots(bridge: ClinicalMLBridge, output_dir: str) -> None:
    """Generates Kaplan-Meier survival curves by archetype and 3x3 Markov transition heatmaps."""

    sns.set_theme(style="whitegrid", palette="colorblind", font="DejaVu Sans")

    # 1. Kaplan-Meier Time-to-Burnout Survival Curves by Archetype
    surv_headers, surv_rows = bridge.fetch_survival_analysis_dataset()
    df_surv = pd.DataFrame(surv_rows, columns=surv_headers)

    fig, ax = plt.subplots(figsize=(10, 6))
    archetypes = [
        "Balanced Resilient",
        "High-Drive / Low-Flexibility",
        "Flexible / Low-Drive",
        "Vulnerable / High Friction",
    ]
    colors = ["#2ca02c", "#d62728", "#1f77b4", "#ff7f0e"]

    for arch, col in zip(archetypes, colors):
        sub = df_surv[df_surv["archetype_name"] == arch]
        if len(sub) == 0:
            continue
        days = np.sort(np.asarray(sub["duration_days"], dtype=float))
        events = np.asarray(sub["event_observed"], dtype=int)

        timeline = np.arange(0, 91)
        surv_prob = np.ones(91)
        current_s = 1.0

        for t in range(1, 91):
            at_risk = np.sum(sub["duration_days"] >= t)
            events_at_t = np.sum(
                (sub["duration_days"] == t) & (sub["event_observed"] == 1)
            )
            if at_risk > 0:
                current_s *= 1.0 - (events_at_t / at_risk)
            surv_prob[t] = current_s

        ax.step(
            timeline,
            surv_prob,
            where="post",
            label=f"{arch} (End S(t)={surv_prob[-1]*100:.1f}%, n={len(sub)})",
            color=col,
            linewidth=2.5,
        )

    ax.set_title(
        "Time-to-Burnout Kaplan-Meier Survival Curves by Archetype",
        fontsize=13,
        fontweight="bold",
        pad=15,
    )
    ax.set_xlabel("Longitudinal Study Duration (Days)")
    ax.set_ylabel("Burnout-Free Survival Probability S(t)")
    ax.set_ylim(0.70, 1.02)
    ax.legend(loc="lower left", frameon=True)
    sns.despine()
    plt.tight_layout(pad=1.5)

    plot_path = os.path.join(output_dir, "kaplan_meier_survival_by_archetype.png")
    fig.savefig(plot_path, dpi=150, bbox_inches="tight")
    plt.close()

    # 2. 3x3 Markov Transition Heatmap
    markov = bridge.compute_markov_transition_matrix()
    fig, ax = plt.subplots(figsize=(7, 6))
    sns.heatmap(
        markov["transition_probabilities"],
        annot=True,
        fmt=".4f",
        cmap="Blues",
        xticklabels=markov["states"],
        yticklabels=markov["states"],
        ax=ax,
        cbar=True,
    )
    ax.set_title(
        "3x3 Row-Stochastic Markov Transition Probability Matrix",
        fontsize=12,
        fontweight="bold",
        pad=15,
    )
    ax.set_xlabel("Target State (t+1)")
    ax.set_ylabel("Current State (t)")
    plt.tight_layout(pad=1.5)

    heatmap_path = os.path.join(output_dir, "markov_transition_heatmap.png")
    fig.savefig(heatmap_path, dpi=150, bbox_inches="tight")
    plt.close()
