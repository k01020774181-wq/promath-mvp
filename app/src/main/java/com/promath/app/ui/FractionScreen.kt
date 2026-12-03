package com.promath.app.ui

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.runtime.key
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import org.json.JSONObject

@Composable
internal fun FractionScreen(s: PlatformState, vm: PlatformViewModel) {
    val title = when (s.screen) {
        "fractionRecords" -> "학생별 학습 기록"
        "fractionHistory" -> s.selectedName + " · 문항별 기록"
        "fractionNext" -> "다음 차시 미리보기"
        else -> "초5 약분과 통분"
    }
    Column(Modifier.fillMaxSize().safeDrawingPadding()) {
        Row(Modifier.fillMaxWidth().padding(horizontal = 12.dp), verticalAlignment = Alignment.CenterVertically) {
            TextButton(enabled = !s.busy, onClick = vm::back) { Text("뒤로") }
            Text(title, Modifier.weight(1f), fontWeight = FontWeight.Bold, fontSize = 18.sp)
            if (s.screen == "fractions") Text(s.study?.optString("label").orEmpty(), color = Muted)
        }
        HorizontalDivider(color = Line)
        if (s.busy) LinearProgressIndicator(Modifier.fillMaxWidth())
        s.error?.let { message ->
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(message, Modifier.weight(1f).padding(8.dp))
                if (s.screen == "fractions") TextButton(onClick = vm::openStudy) { Text("진도 다시 읽기") }
            }
        }
        when (s.screen) {
            "fractions" -> s.study?.let { progress -> StudyPage(progress, s.busy, vm) }
            "fractionNext" -> s.nextLesson?.let { next ->
                Column(Modifier.verticalScroll(rememberScrollState()).padding(20.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    Heading(next.getString("title"))
                    Text(next.getString("description"))
                    Text(next.getString("formula"), fontSize = 22.sp)
                }
            }
            "fractionRecords" -> LazyColumn(contentPadding = PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                if (s.records.length() == 0) item { Text("등록된 학생이 없습니다.") }
                items(s.records.length()) { i ->
                    val r = s.records.getJSONObject(i)
                    Column(Modifier.fillMaxWidth().mockCard {
                        if (!s.busy) vm.openHistory(r.getString("id"), r.getString("name"))
                    }.padding(14.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        Heading(r.getString("name") + " · " + r.getString("username"))
                        val round = if (r.getInt("round_size") > 0) " · 이번 단계 ${r.getInt("cursor")}/${r.getInt("round_size")}문항" else ""
                        Text(r.getString("phase") + " " + r.getString("concept") + round)
                        Text("누적 정답 ${r.getInt("correct")} / 제출 ${r.getInt("total")}", color = Muted)
                    }
                }
            }
            "fractionHistory" -> s.history?.let { page ->
                val items = page.getJSONArray("items")
                key(page) {
                    LazyColumn(contentPadding = PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                        if (items.length() == 0) item { Text("아직 제출한 답이 없습니다.") }
                        items(items.length()) { i ->
                            val r = items.getJSONObject(i)
                            Column(Modifier.fillMaxWidth().mockCard().padding(14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                                Text(r.getString("phase") + " · " + r.getString("concept"), color = Muted)
                                Text(r.getString("prompt"))
                                Text((if (r.getBoolean("correct")) "정답" else "오답") + " · 학생 답 ${r.getString("submitted")} · 정답 ${r.getString("answer")}")
                                Text(r.getString("solution"), color = Muted)
                                if (r.getBoolean("hinted")) Text("힌트 사용")
                            }
                        }
                        if (page.getInt("before") != 0) item {
                            OutlinedButton(enabled = !s.busy, onClick = { vm.openHistory(s.selectedStudent, s.selectedName, page.getInt("before")) }) { Text("이전 기록 50개 보기") }
                        }
                    }
                }
            }
        }
    }
}

@Composable private fun Heading(text: String) = Text(text, fontSize = 20.sp, fontWeight = FontWeight.Bold)

@Composable private fun StudyPage(p: JSONObject, busy: Boolean, vm: PlatformViewModel) {
    val feedback = p.optJSONObject("feedback")
    val concept = p.optJSONObject("concept")
    val phase = p.getString("phase")
    val question = p.optJSONObject("question")
    key(phase, p.getInt("cursor"), feedback != null) {
        Row(Modifier.fillMaxSize().padding(horizontal = 16.dp, vertical = 8.dp), horizontalArrangement = Arrangement.spacedBy(18.dp)) {
            Column(Modifier.weight(0.9f).fillMaxHeight().verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                when {
                    feedback != null -> {
                        Heading(if (feedback.getBoolean("correct")) "정답입니다" else "풀이를 확인하세요")
                        Text(feedback.getString("prompt"))
                        Text("내 답  " + feedback.getString("submitted"), color = Muted)
                    }
                    concept != null -> {
                        Text("개념 ${concept.getInt("index")} / 4", color = Muted)
                        Heading(concept.getString("title"))
                        Text(concept.getString("explanation"))
                        Text(concept.getString("formula"), fontWeight = FontWeight.Bold)
                    }
                    phase == "ready" -> {
                        Heading("약분과 통분")
                        Text("크기가 같은 분수를 만들고, 두 분수를 통분해 어느 쪽이 더 큰지 비교합니다.")
                        Text("강의에서는 네 개념을 차례로 읽고 예제를 풉니다. 힌트를 쓰면 같은 개념의 예제가 한 문제 늘어납니다.", color = Muted)
                    }
                    phase == "done" -> { Heading("약분과 통분 통과"); Text("학습 기록이 저장되었습니다.") }
                    else -> { Heading(p.getString("label")); Text(if (phase.endsWith("extra")) "보충 문항을 모두 맞히면 통과합니다." else "20문항을 모두 맞히면 통과합니다.") }
                }
                if (p.getString("notice").isNotBlank()) Text(p.getString("notice"), color = Muted)
                if (question != null) {
                    val pos = p.getInt("cursor")
                    val total = p.getInt("total")
                    Text("문항 ${pos + 1} / $total", color = Muted)
                    StripeProgress(pos.toFloat()/total)
                }
            }
            Column(Modifier.weight(1.1f).fillMaxHeight().verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                when {
                    feedback != null -> {
                        Heading("정답  " + feedback.getString("answer"))
                        Text(feedback.getString("solution"))
                        Button(enabled = !busy, onClick = { vm.studyAction("continue") }) { Text(if (phase == "done") "학습 결과 보기" else "계속하기") }
                    }
                    phase == "ready" -> {
                        Button(enabled = !busy, onClick = { vm.studyAction("lecture") }) { Text("강의 시작") }
                        OutlinedButton(enabled = !busy, onClick = { vm.studyAction("pre") }) { Text("바로 테스트 · 20문항") }
                        Text("사전 테스트에서 18~19개를 맞히면 보충 10문항에 도전합니다.", color = Muted)
                        Text("다음 차시 · 분모가 다른 분수의 덧셈 (잠김)", color = Muted)
                    }
                    phase == "done" -> Button(enabled = !busy, onClick = vm::openFractionNext) { Text("다음 차시 열기 · 분수의 덧셈") }
                    question != null -> {
                        Heading(question.getString("prompt"))
                        val choices = question.getJSONArray("choices")
                        for (i in 0 until choices.length()) {
                            val choice = choices.getString(i)
                            OutlinedButton(modifier = Modifier.fillMaxWidth(), enabled = !busy, onClick = { vm.studyAction("answer", choice) }) { Text(choice, fontSize = 18.sp) }
                        }
                        if (phase == "lecture") {
                            if (p.getBoolean("hinted")) Text("힌트 · " + question.getString("hint"))
                            else TextButton(enabled = !busy, onClick = { vm.studyAction("hint") }) { Text("힌트 보기 · 예제 1문항 추가") }
                        }
                    }
                }
            }
        }
    }
}
