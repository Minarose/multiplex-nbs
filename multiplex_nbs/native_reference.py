"""Reference pages drawn with desktop widgets: one layout, short sections and explanatory figures."""
import tkinter as tk
from tkinter import ttk

from . import __version__
from .native_figures import METHODS, draw_data_sketch, draw_method_figure, draw_null_sketch, follow_width


TOPICS = {
    "method": "Choose a method",
    "interpret": "Interpret a result",
    "inputs": "Prepare inputs",
    "cite": "Citations and credits",
}

LEADS = {
    "method": ("All three methods identify connected components from suprathreshold edge statistics and evaluate "
               "their extent or mass against permutation-derived null distributions. They differ in how connected "
               "components are defined and how layers are incorporated into the analysis."),
    "interpret": ("The corrected p-value applies to the connected component as a whole, not to individual edges, "
                  "nodes, or layers."),
    "inputs": ("One undirected connectivity matrix per participant, or one matrix per layer, with the same nodes "
               "in the same order for everyone."),
    "cite": f"Multiplex-NBS {__version__}. Record the version and your settings (shown with every result) when you report an analysis.",
}


def paragraph(parent, text, style="TLabel", pady=(0, 12)):
    label = ttk.Label(parent, text=text, style=style, justify="left", anchor="w", wraplength=650)
    label.pack(anchor="w", fill="x", pady=pady)
    return follow_width(label, 140, 760)


def section(parent, title, text=None, bullets=()):
    ttk.Label(parent, text=title, style="Heading.TLabel").pack(anchor="w", pady=(30, 10))
    if text:
        paragraph(parent, text)
    for item in bullets:
        paragraph(parent, "•  " + item, pady=(0, 8))


def _figure(app, parent, draw, height, **options):
    """A canvas sketch that follows the window width and the colour mode."""
    canvas = tk.Canvas(parent, height=height, width=1, bd=0, highlightthickness=0)
    canvas.pack(fill="x", pady=(18, 6))
    redraw = lambda _event=None: draw(canvas, app.colors, app.family, **options)
    canvas.bind("<Configure>", redraw)
    canvas.bind("<<ThemeChanged>>", redraw)
    return canvas


def _method_cards(app, parent):
    row = ttk.Frame(parent)
    row.pack(fill="x", pady=(18, 0))
    details = {
        "classic": ("Identifies connected components within a single adjacency matrix, with significance assessed "
                    "through permutation testing.",
                    "Component statistic: number of suprathreshold edges (extent) or summed edge statistics "
                    "(mass), optionally with the threshold subtracted (intensity)."),
        "layerwise": ("Identifies connected components independently within each layer, with permutation testing "
                      "controlling family-wise error across all layers.",
                      "Component statistic: number of nodes (extent) or summed edge statistics (mass), optionally "
                      "with the threshold subtracted (intensity), within each layer."),
        "multiplex": ("Links active nodes across adjacent layers, allowing connected components to evolve without "
                      "requiring identical edges across layers. Significance is assessed through permutation testing.",
                      "Component statistic: number of nodes (extent) or summed edge statistics (mass), optionally "
                      "with the threshold subtracted (intensity), summed across layers."),
    }
    cards = []
    for key, name in METHODS.items():
        card = ttk.Frame(row, style="Card.TFrame", padding=(18, 16, 18, 18))
        cards.append(card)
        ttk.Label(card, text=name, style="CardTitle.TLabel").pack(anchor="w", pady=(0, 10))
        canvas = tk.Canvas(card, height=150, width=1, bd=0, highlightthickness=0)
        canvas.pack(fill="x", pady=(0, 12))
        redraw = lambda _event=None, c=canvas, k=key: draw_method_figure(c, app.colors, app.family, k, legend=False, labels=False)
        canvas.bind("<Configure>", redraw)
        canvas.bind("<<ThemeChanged>>", redraw)
        use, size = details[key]
        for text, style in ((use, "Card.TLabel"), (size, "CardMuted.TLabel")):
            label = ttk.Label(card, text=text, style=style, wraplength=240, justify="left")
            label.pack(anchor="w", fill="x", pady=(0, 6))
            follow_width(label, 160, 600)

    def arrange(event):
        columns = 3 if event.width >= 840 else 1
        for index, card in enumerate(cards):
            card.grid(row=index // columns, column=index % columns, sticky="nsew",
                      padx=(0, 14 if columns == 3 and index < 2 else 0), pady=(0, 0 if columns == 3 else 14))
        for index in range(3):
            row.columnconfigure(index, weight=1 if columns == 3 else 0, uniform="method" if columns == 3 else "")
        row.columnconfigure(0, weight=1)
    row.bind("<Configure>", arrange)


def reference_page(app, parent, topic):
    ttk.Label(parent, text="REFERENCE", style="Kicker.TLabel").pack(anchor="w")
    ttk.Label(parent, text=TOPICS[topic], style="PageTitle.TLabel").pack(anchor="w", pady=(6, 14))
    paragraph(parent, LEADS[topic], "Lead2.TLabel", pady=(0, 6))

    if topic == "method":
        _method_cards(app, parent)
        paragraph(parent, "Within a single layer, edge-based and node-based approaches identify the same connected "
                  "components, but extent counts edges in Classic NBS and participating nodes in the node-based "
                  "methods. In Multiplex-NBS, extent counts the nodes in a component summed across layers, so a node "
                  "that participates in several layers is counted once in each.", "Muted.TLabel", pady=(18, 0))
        section(parent, "How the correction works", bullets=(
            "Compute a test statistic for every edge in every layer, such as Welch's t for two groups.",
            "Keep the edges above the primary threshold and find the connected components.",
            "Repeat with shuffled labels many times and record the largest component each time. A component's "
            "corrected p is the share of permutations with a component at least as large.",
        ))
        toggle = ttk.Button(parent, text="If you used the original NBS toolbox")
        toggle.pack(anchor="w", pady=(20, 0))
        details = ttk.Frame(parent)

        def show_details():
            if details.winfo_manager():
                details.pack_forget()
            else:
                details.pack(fill="x", after=toggle)
        toggle.configure(command=show_details)
        section(details, "Differences from NBS Connectome v1.2", bullets=(
            "A design matrix and contrast give the same GLM t or F test. The two-group shortcut uses Welch's t.",
            "Classic one-sample tests threshold the signed mean, as in v1.2. Multiplex one-sample tests use a t statistic.",
            "Corrected p uses (1 + exceedances) / (1 + permutations); v1.2 uses exceedances / permutations.",
        ))
    elif topic == "interpret":
        _figure(app, parent, draw_null_sketch, 230)
        section(parent, "What you can say", "A significant component identifies a connected pattern of network "
                "differences or associations that is unlikely under the null hypothesis, after correction for "
                "multiple comparisons. The component identifies the nodes and layers contributing to this pattern.")
        section(parent, "What you cannot say", bullets=(
            "That any individual edge, node, or layer within a significant component is independently significant.",
            "That the component's boundaries identify precisely where an effect begins or ends. Its spatial and "
            "layer-wise extent is descriptive.",
        ))
        section(parent, "Decide in advance", "Choose the method, primary threshold, statistical contrast, and "
                "component metric before confirmatory analysis. Exploring alternative settings can help assess "
                "robustness, but selecting results based on significance introduces additional comparisons not "
                "accounted for by the permutation correction.")
        section(parent, "Assumptions", bullets=(
            "Unrestricted label permutation requires observations to be exchangeable under the null hypothesis.",
            "Paired comparisons require permutations that preserve subject pairing, such as within-subject "
            "condition swaps or sign-flipping paired differences.",
            "Freedman–Lane permutation accommodates nuisance regressors by permuting residuals from a reduced GLM. "
            "Validity depends on the error structure and exchangeability assumptions.",
        ))
        section(parent, "Example", "In the demonstration dataset, Classic NBS at 100 ms identified a component "
                "containing 3 edges connecting 4 nodes (intensity = 8.36, FWE-corrected p = 0.0001; primary "
                "threshold = 3, 9,999 permutations).")
    elif topic == "inputs":
        _figure(app, parent, draw_data_sketch, 210)
        section(parent, "One combined file", bullets=(
            "Python .npz: W with shape participants × nodes × nodes × layers, for example (40, 32, 32, 8).",
            "MATLAB v7 .mat: W as nodes × nodes × layers × participants, or a cell array with one entry per participant.",
            "Leave out the layer dimension for one network per participant. Matrices must be real, finite and symmetric.",
        ))
        section(parent, "One ZIP per group", "Put each participant's .mat or .npy file (or .csv, .tsv, .txt for one "
                "network) in a folder for its group and zip each folder. Participants are ordered by file name.")
        section(parent, "Study design", bullets=(
            "Two groups: one group label per participant.",
            "Paired conditions: each pair ID appears twice; the first observation is compared with the second.",
            "One sample: signed maps tested against zero.",
            "GLM: a design matrix X (one row per participant) and a contrast C.",
        ))
        section(parent, "Layers and coordinates", bullets=(
            "axis_name, axis_unit and axis_values label the layers, for example Frequency, Hz, 1–100.",
            "node_coordinates (nodes × 3, MNI mm) enable the brain view; node_labels name the nodes.",
        ))
    else:
        section(parent, "Original method", "Zalesky A, Fornito A, Bullmore ET. Network-based statistic: identifying "
                "differences in brain networks. NeuroImage (2010) 53: 1197–1207. doi:10.1016/j.neuroimage.2010.06.041")
        ttk.Button(parent, text="Copy DOI link",
                   command=lambda: app.copy("https://doi.org/10.1016/j.neuroimage.2010.06.041")).pack(anchor="w")
        section(parent, "Statistical foundations", bullets=(
            "Nichols TE, Holmes AP. Nonparametric permutation tests for functional neuroimaging: a primer with "
            "examples. Human Brain Mapping (2002) 15: 1–25. doi:10.1002/hbm.1058",
            "Maris E, Oostenveld R. Nonparametric statistical testing of EEG- and MEG-data. Journal of "
            "Neuroscience Methods (2007) 164: 177–190. doi:10.1016/j.jneumeth.2007.03.024",
        ))
        section(parent, "Software contributors", "Minarose M. Ismail¹˒² · Brady J. Williamson³ · Darren S. Kadis¹˒²")
        paragraph(parent, "¹ Department of Physiology, University of Toronto, Toronto, Canada\n"
                          "² Neurosciences & Mental Health, The Hospital for Sick Children, Toronto, Canada\n"
                          "³ Department of Radiology, College of Medicine, University of Cincinnati, Cincinnati, USA",
                  "Muted.TLabel")
        section(parent, "Example data", "The brain demo uses 32 nodes of the openly licensed structural connectome "
                "of Škoch et al. (2022), with AAL centroids (Tzourio-Mazoyer et al., 2002). Participants, groups, "
                "layers and effects are simulated.")
        section(parent, "Licence and source code", "Multiplex-NBS is free software under the GNU General Public "
                "License v3 or later. The Python package, MATLAB toolbox, documentation and downloads are at "
                "github.com/Minarose/multiplex-nbs.")
        ttk.Button(parent, text="Copy project link",
                   command=lambda: app.copy("https://github.com/Minarose/multiplex-nbs")).pack(anchor="w")
        section(parent, "Further reading", "Sassenhagen J, Draschkow D. Cluster-based permutation tests of MEG/EEG "
                "data do not establish significance of effect latency or location. Psychophysiology (2019) 56: e13335.")
    ttk.Separator(parent).pack(fill="x", pady=(36, 22))
    ttk.Button(parent, text="Return to " + app.page_title(app.return_page), command=lambda: app.show(app.return_page)).pack(anchor="w")
