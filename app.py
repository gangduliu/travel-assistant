import gradio as gr
import pandas as pd
from ai_service import (
    GRANULARITY_BALANCED,
    GRANULARITY_DETAILED,
    GRANULARITY_OVERVIEW,
    preview_plan_from_trip,
    preview_todos_from_trip,
)
from config import PORT
from plan_service import (
    clear_plan,
    confirm_add_preview_plan,
    format_plan_summary,
    plan_to_df,
)
from todo_service import (
    add_todo,
    clear_all_todos,
    clear_completed_todos,
    confirm_add_preview_todos,
    format_progress_text,
    sync_todos_from_df,
)
from trip_service import (
    add_trip_segment,
    clear_trip_segments,
    delete_trip_segment,
    format_segments_list,
    format_segments_summary,
)

with gr.Blocks(title="Travel Assistant") as demo:
    trip_segments_state = gr.State([])
    plan_state = gr.State([])
    todos_state = gr.State([])

    gr.Markdown("## Travel Assistant")
    gr.Markdown("Build multi-segment trips, generate daily trip plans, and track travel to-dos.")

    with gr.Row(equal_height=False):
        with gr.Column(scale=1):
            gr.Markdown("### 🗺️ Travel Information")
            dest_in = gr.Textbox(
                label="Destination *",
                placeholder="e.g., Bangkok",
            )
            with gr.Row():
                start_date_in = gr.DateTime(
                    label="Start Date *",
                    include_time=False,
                    type="string",
                )
                end_date_in = gr.DateTime(
                    label="End Date *",
                    include_time=False,
                    type="string",
                )
            with gr.Row():
                add_seg_btn = gr.Button("Add Trip", variant="primary")
                del_seg_btn = gr.Button("Delete Last", variant="secondary")
                clear_seg_btn = gr.Button("Clear", variant="secondary")

            seg_status = gr.Markdown()
            segments_summary = gr.Markdown(format_segments_summary([]))
            segments_list_md = gr.Markdown(format_segments_list([]))

        with gr.Column(scale=2):
            gr.Markdown("### 🗓️ Custom Trip Plan")
            with gr.Row():
                granularity_in = gr.Radio(
                    label="Detail Level",
                    choices=[
                        ("3 Slots · Detailed", GRANULARITY_DETAILED),
                        ("2 Slots · Balanced", GRANULARITY_BALANCED),
                        ("1 Slot · Overview", GRANULARITY_OVERVIEW),
                    ],
                    value=GRANULARITY_DETAILED,
                    scale=3,
                )
                gen_plan_btn = gr.Button("Generate Preview", variant="primary", scale=1)

            plan_status = gr.Markdown()
            plan_preview = gr.Textbox(
                label="Editable Preview (Day | Date | Destination | Time Slot | Activity & Notes)",
                placeholder="Generate a preview first, edit lines if needed, then apply to the full-width table below.",
                lines=4,
                interactive=True,
            )
            with gr.Row():
                apply_plan_btn = gr.Button("Apply to Table", variant="primary", scale=2)
                clear_plan_btn = gr.Button("Clear Plan", variant="secondary", scale=1)

    plan_summary = gr.Markdown(format_plan_summary([]))
    plan_df = gr.Dataframe(
        value=plan_to_df([]),
        headers=["Day", "Date", "Destination", "Time Slot", "Activity & Notes"],
        interactive=False,
        wrap=True,
    )

    gr.Markdown("---")

    gr.Markdown("### ✅ Travel To-Do Items")
    progress_md = gr.Markdown(format_progress_text([]))

    with gr.Row():
        todo_in = gr.Textbox(
            label="New To-Do",
            placeholder="e.g., Book airport transfer or hotel",
            scale=4,
        )
        add_todo_btn = gr.Button("Add", variant="secondary", scale=1)

    todo_df = gr.Dataframe(
        value=pd.DataFrame([], columns=["Completed", "To-Do"]),
        headers=["Completed", "To-Do"],
        datatype=["bool", "str"],
        interactive=True,
        wrap=True,
    )

    auto_todo_btn = gr.Button("Generate To-Do Preview", variant="primary")
    todo_status = gr.Markdown()
    todo_preview = gr.Textbox(
        label="Editable To-Do Preview (One Item Per Line)",
        placeholder="Click 'Generate To-Do Preview' to draft missing tasks, edit freely, then confirm.",
        lines=4,
        interactive=True,
    )
    with gr.Row():
        confirm_todo_btn = gr.Button("Confirm Add to Table", variant="primary", scale=2)
        clear_done_btn = gr.Button("Clear Completed", variant="secondary", scale=1)
        clear_all_btn = gr.Button("Clear All", variant="secondary", scale=1)

    def _handle_add_seg(dest, start_d, end_d, segs):
        new_segs, _, summary, d_out, s_out, e_out, status = add_trip_segment(
            dest, start_d, end_d, segs
        )
        return new_segs, format_segments_list(new_segs), summary, d_out, s_out, e_out, status

    def _handle_del_seg(segs):
        new_segs, _, summary, status = delete_trip_segment(segs)
        return new_segs, format_segments_list(new_segs), summary, status

    def _handle_clear_seg(segs):
        new_segs, _, summary, status = clear_trip_segments(segs)
        return new_segs, format_segments_list(new_segs), summary, status

    add_seg_btn.click(
        _handle_add_seg,
        [dest_in, start_date_in, end_date_in, trip_segments_state],
        [
            trip_segments_state,
            segments_list_md,
            segments_summary,
            dest_in,
            start_date_in,
            end_date_in,
            seg_status,
        ],
    )
    del_seg_btn.click(
        _handle_del_seg,
        [trip_segments_state],
        [trip_segments_state, segments_list_md, segments_summary, seg_status],
    )
    clear_seg_btn.click(
        _handle_clear_seg,
        [trip_segments_state],
        [trip_segments_state, segments_list_md, segments_summary, seg_status],
    )

    gen_plan_btn.click(
        preview_plan_from_trip,
        [trip_segments_state, granularity_in, plan_preview],
        [plan_preview, plan_status],
    )
    apply_plan_btn.click(
        confirm_add_preview_plan,
        [plan_preview, plan_state],
        [plan_state, plan_df, plan_summary, plan_preview, plan_status],
    )
    clear_plan_btn.click(
        clear_plan,
        [plan_state],
        [plan_state, plan_df, plan_summary, plan_status],
    )

    add_todo_btn.click(
        add_todo,
        [todo_in, todos_state],
        [todos_state, todo_df, todo_in, progress_md],
    )
    todo_in.submit(
        add_todo,
        [todo_in, todos_state],
        [todos_state, todo_df, todo_in, progress_md],
    )
    todo_df.change(
        sync_todos_from_df,
        [todo_df, todos_state],
        [todos_state, progress_md],
    )
    auto_todo_btn.click(
        preview_todos_from_trip,
        [trip_segments_state, todos_state, todo_preview],
        [todo_preview, todo_status],
    )
    confirm_todo_btn.click(
        confirm_add_preview_todos,
        [todo_preview, todos_state],
        [todos_state, todo_df, progress_md, todo_preview, todo_status],
    )
    clear_done_btn.click(
        clear_completed_todos,
        [todos_state],
        [todos_state, todo_df, progress_md, todo_status],
    )
    clear_all_btn.click(
        clear_all_todos,
        [todos_state],
        [todos_state, todo_df, progress_md, todo_status],
    )

if __name__ == "__main__":
    demo.launch(
        server_name="0.0.0.0",
        server_port=PORT,
        theme=gr.themes.Default(primary_hue="teal", secondary_hue="teal"),  # type: ignore
    )