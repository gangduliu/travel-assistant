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

with gr.Blocks(title="旅行助手") as demo:
    trip_segments_state = gr.State([])
    todos_state = gr.State([])

    gr.Markdown("## 旅行助手\n支持多段行程自动衔接出发地与开始日期，一键生成待办预览，确认后再追加到表格。")

    with gr.Row():
        with gr.Column():
            gr.Markdown("### 🗺️ 旅行基本信息")
            with gr.Row():
                origin_in = gr.Textbox(label="出发地", placeholder="例如：深圳")
                dest_in = gr.Textbox(label="目的地", placeholder="例如：曼谷")
            with gr.Row():
                start_date_in = gr.DateTime(
                    label="开始日期",
                    include_time=False,
                    type="string",
                )
                end_date_in = gr.DateTime(
                    label="结束日期",
                    include_time=False,
                    type="string",
                )
            add_seg_btn = gr.Button("＋ 加入行程段", variant="secondary")
            seg_status = gr.Markdown()
            segments_summary = gr.Markdown(format_segments_summary([]))
            segments_df = gr.Dataframe(
                value=segments_to_df([]),
                headers=["段号", "出发地", "目的地", "开始日期", "结束日期", "天数"],
                interactive=False,
                wrap=True,
            )
            with gr.Row():
                del_seg_in = gr.Textbox(
                    label="删除段号",
                    placeholder="输入段号，如 1",
                    scale=2,
                )
                del_seg_btn = gr.Button("删除该段", variant="secondary", scale=1)
                clear_seg_btn = gr.Button("清空行程段", variant="secondary", scale=1)

        with gr.Column():
            gr.Markdown("### ✅ 旅途待办事项")
            progress_md = gr.Markdown(format_progress_text([]))
            with gr.Row():
                todo_in = gr.Textbox(label="新增待办", placeholder="例如：确认签证与酒店预订", scale=3)
                add_todo_btn = gr.Button("＋ 添加", variant="secondary", scale=1)

            auto_todo_btn = gr.Button("✨ 自动生成待办预览", variant="primary")
            todo_preview = gr.Textbox(
                label="待办生成预览（可编辑，每行一条）",
                placeholder="点击上方“自动生成待办预览”后，生成的待办会显示在这里，可修改或删除不需要的行...",
                lines=5,
                interactive=True,
            )
            with gr.Row():
                confirm_todo_btn = gr.Button("确认追加到表格", variant="primary", scale=2)
                clear_done_btn = gr.Button("清理已完成", variant="secondary", scale=1)
                clear_all_btn = gr.Button("清空全部待办", variant="secondary", scale=1)

            todo_status = gr.Markdown()
            todo_df = gr.Dataframe(
                value=pd.DataFrame([], columns=["完成", "待办"]),
                headers=["完成", "待办"],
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