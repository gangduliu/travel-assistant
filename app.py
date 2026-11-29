import gradio as gr
import pandas as pd
from ai_service import preview_todos_from_trip
from config import PORT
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
    format_segments_summary,
    segments_to_df,
)

with gr.Blocks(title="Travel Assistant") as demo:
    trip_segments_state = gr.State([])
    todos_state = gr.State([])

    gr.Markdown("## Travel Assistant\nSupports multi-segment trips with automatic connection of departure and start dates, one-click generation of to-do previews, and confirmation before adding to the table.")

    with gr.Row():
        with gr.Column():
            gr.Markdown("### 🗺️ Travel Information")
            with gr.Row():
                origin_in = gr.Textbox(label="Origin", placeholder="e.g., Shenzhen")
                dest_in = gr.Textbox(label="Destination", placeholder="e.g., Bangkok")
            with gr.Row():
                start_date_in = gr.DateTime(
                    label="Start Date",
                    include_time=False,
                    type="string",
                )
                end_date_in = gr.DateTime(
                    label="End Date",
                    include_time=False,
                    type="string",
                )
            add_seg_btn = gr.Button("Add Trip Segment", variant="secondary")
            seg_status = gr.Markdown()
            segments_summary = gr.Markdown(format_segments_summary([]))
            segments_df = gr.Dataframe(
                value=segments_to_df([]),
                headers=["Segment ID", "Origin", "Destination", "Start Date", "End Date", "Duration"],
                interactive=False,
                wrap=True,
            )
            with gr.Row():
                del_seg_in = gr.Textbox(
                    label="Delete Segment ID",
                    placeholder="Enter segment ID, e.g., 1",
                    scale=2,
                )
                del_seg_btn = gr.Button("Delete This Segment", variant="secondary", scale=1)
                clear_seg_btn = gr.Button("Clear Trip Segments", variant="secondary", scale=1)

        with gr.Column():
            gr.Markdown("### ✅ Travel To-Do Items")
            progress_md = gr.Markdown(format_progress_text([]))
            with gr.Row():
                todo_in = gr.Textbox(label="Add To-Do", placeholder="e.g., Confirm visa and hotel booking", scale=3)
                add_todo_btn = gr.Button("Add", variant="secondary", scale=1)

            auto_todo_btn = gr.Button("Generate To-Do Preview", variant="primary")
            todo_preview = gr.Textbox(
                label="To-Do Preview (Editable, One Item Per Line)",
                placeholder="Click the 'Generate To-Do Preview' button above to generate to-dos here, which can then be edited or deleted as needed...",
                lines=5,
                interactive=True,
            )
            with gr.Row():
                confirm_todo_btn = gr.Button("Confirm Add to Table", variant="primary", scale=2)
                clear_done_btn = gr.Button("Clear Completed", variant="secondary", scale=1)
                clear_all_btn = gr.Button("Clear All To-Do Items", variant="secondary", scale=1)

            todo_status = gr.Markdown()
            todo_df = gr.Dataframe(
                value=pd.DataFrame([], columns=["Completed", "To-Do"]),
                headers=["Completed", "To-Do"],
                datatype=["bool", "str"],
                interactive=True,
                wrap=True,
            )

    add_seg_btn.click(
        add_trip_segment,
        [origin_in, dest_in, start_date_in, end_date_in, trip_segments_state],
        [
            trip_segments_state,
            segments_df,
            segments_summary,
            origin_in,
            dest_in,
            start_date_in,
            end_date_in,
            seg_status,
        ],
    )
    del_seg_btn.click(
        delete_trip_segment,
        [del_seg_in, trip_segments_state],
        [trip_segments_state, segments_df, segments_summary, origin_in, start_date_in, seg_status],
    )
    clear_seg_btn.click(
        clear_trip_segments,
        [trip_segments_state],
        [trip_segments_state, segments_df, segments_summary, origin_in, start_date_in, seg_status],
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
        theme=gr.themes.Default(primary_hue="teal", secondary_hue="teal"), # type: ignore
    )