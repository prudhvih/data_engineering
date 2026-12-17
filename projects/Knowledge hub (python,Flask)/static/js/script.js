function toggleTopic(topicId, button) {

    const childContainer = document.getElementById(topicId);

    if (!childContainer) return;

    const isExpanded = !childContainer.hidden;

    childContainer.hidden = isExpanded;

    button.classList.toggle("expanded", !isExpanded);

    button.setAttribute("aria-expanded", String(!isExpanded));
}


function toggleSelectedTopic(event, topicId, link) {

    // Only toggle when clicking an already selected topic
    if (!link.classList.contains("active")) {
        return;
    }

    const childContainer = document.getElementById(topicId);

    if (!childContainer) {
        return;
    }

    // Prevent page reload
    event.preventDefault();

    // Toggle child topics
    const isExpanded = !childContainer.hidden;

    childContainer.hidden = isExpanded;

    // Update arrow
    const topicRow = link.closest(".topic-row");
    const button = topicRow.querySelector(".collapse-btn");

    if (button) {
        button.classList.toggle("expanded", !isExpanded);
        button.setAttribute("aria-expanded", String(!isExpanded));
    }
}

document.addEventListener("DOMContentLoaded", function () {

    const activeTopic = document.querySelector(".sidebar-topic.active");

    if (!activeTopic) return;

    // Find all parent containers of the selected topic
    let parent = activeTopic.closest(".nested-sidebar");

    while (parent) {

        parent.hidden = false;

        // Find the arrow belonging to this parent
        const topicRow = parent.previousElementSibling;

        if (topicRow) {
            const button = topicRow.querySelector(".collapse-btn");

            if (button) {
                button.classList.add("expanded");
                button.setAttribute("aria-expanded", "true");
            }
        }

        parent = parent.parentElement.closest(".nested-sidebar");
    }

    // Also expand children of the selected topic
    const topicItem = activeTopic.closest(".topic-tree-item");

    if (topicItem) {
        const childContainer = topicItem.querySelector(":scope > .nested-sidebar");

        if (childContainer) {
            childContainer.hidden = false;

            const button = topicItem.querySelector(":scope > .topic-row .collapse-btn");

            if (button) {
                button.classList.add("expanded");
                button.setAttribute("aria-expanded", "true");
            }
        }
    }

});
